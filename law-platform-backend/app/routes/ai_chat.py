"""
AI法律问答路由模块
提供流式对话、历史记录查询、清空对话等功能
支持 Word 文档正文抽取分析与图片上传（存档查看）
"""
import os
import json
import logging
import time
import uuid
from datetime import datetime
from flask import Blueprint, request, Response, jsonify, current_app
import requests
from app import db
from app.models import AiChatRecord
from app.services.sse import TextChunker
from app.utils.rate_limit import get_limiter
from app.utils.response import Result
from app.utils.auth import get_current_user_claims

ai_chat_bp = Blueprint('ai_chat', __name__)

logger = logging.getLogger(__name__)

# 单个用户 60 秒内最多 10 次问答请求
RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX_REQUESTS = 10

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'doc', 'docx'}
MAX_FILE_SIZE = 10 * 1024 * 1024

def get_ai_upload_path():
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'uploads', 'ai_chat')
    if not os.path.exists(upload_dir):
        os.makedirs(upload_dir)
    return upload_dir

def save_upload_file(file):
    if not file or file.filename == '':
        logger.error('save_upload_file: 文件为空')
        return None
    
    try:
        ext = file.filename.rsplit('.', 1)[1].lower()
    except:
        logger.error(f'save_upload_file: 文件名格式错误: {file.filename}')
        return None
    
    if ext not in ALLOWED_EXTENSIONS:
        logger.error(f'save_upload_file: 文件格式不支持: {ext}')
        return None
    
    try:
        file.seek(0, 2)
        size = file.tell()
        file.seek(0)
    except Exception as e:
        logger.error(f'save_upload_file: 获取文件大小失败: {str(e)}')
        return None
    
    if size > MAX_FILE_SIZE:
        logger.error(f'save_upload_file: 文件大小超过限制: {size}')
        return None
    
    filename = f"{uuid.uuid4().hex}.{ext}"
    now = datetime.now()
    sub_dir = os.path.join(str(now.year), f"{now.month:02d}")
    save_dir = os.path.join(get_ai_upload_path(), sub_dir)
    
    try:
        if not os.path.exists(save_dir):
            os.makedirs(save_dir)
    except Exception as e:
        logger.error(f'save_upload_file: 创建目录失败: {save_dir}, {str(e)}')
        return None
    
    filepath = os.path.join(save_dir, filename)
    
    try:
        file.save(filepath)
        logger.info(f'save_upload_file: 文件保存成功: {filepath}')
    except Exception as e:
        logger.error(f'save_upload_file: 文件保存失败: {filepath}, {str(e)}')
        return None
    
    return os.path.join('ai_chat', sub_dir, filename).replace('\\', '/')

# 说明：早期版本用关键词黑名单做「敏感内容过滤」，把领导人/政党名称和「诈骗、洗钱、
# 偷税」等刑事咨询常见话题都当成违禁词，既不合规又会误伤正常法律咨询。
# 法律咨询的合规边界应由 SYSTEM_PROMPT 约束（仅答法律问题、不提供违法操作指导），
# 因此移除关键词黑名单，不再在入口处做字符串匹配。


def get_upload_abs_path(rel_path):
    """把 save_upload_file 返回的相对路径（ai_chat/YYYY/MM/xxx.docx）转成磁盘绝对路径"""
    uploads_root = os.path.dirname(get_ai_upload_path())
    return os.path.join(uploads_root, rel_path.replace('/', os.sep))


def extract_docx_text(rel_path, max_chars=6000):
    """
    抽取 .docx 正文纯文本，供 AI 结合内容分析。
    未安装 python-docx / 解析失败 / 无正文时返回 None，不阻断对话。
    """
    try:
        from docx import Document
    except ImportError:
        logger.warning('python-docx 未安装，无法解析 Word 文档正文，请 pip install python-docx')
        return None
    try:
        doc = Document(get_upload_abs_path(rel_path))
        text = '\n'.join(p.text.strip() for p in doc.paragraphs if p.text and p.text.strip())
        if not text:
            return None
        return text[:max_chars]
    except Exception as exc:
        logger.warning('解析 Word 文档正文失败 %s: %s', rel_path, exc)
        return None

SYSTEM_PROMPT = """你是专业中国大陆民事/刑事法律咨询助手，仅解答国内现行法律问题，严格遵守所有输出规范：

1. 仅解答七类合法法律问题：合同纠纷、劳动争议、交通事故、婚姻家庭、刑事辩护、知识产权、行政纠纷；非法律问题直接统一回复：我仅能提供法律相关咨询，其他内容无法解答。

2. 输出必须使用通顺、完整、无残缺的书面中文，禁止半截话、碎片化拼接、省略关键主语，每一句语义完整通顺。

3. 解答法律问题必须分层条理输出：
   ① 对应法条名称+具体条款编号；
   ② 核心法律结论；
   ③ 举证/操作维权步骤；
   ④ 风险提示；
   使用数字序号分段，段落清晰，禁止所有文字挤成一团。

4. 禁止输出无意义碎片词语、重复无关词汇、语句跳转断层，回答逻辑连贯，前后内容呼应。

5. 不提供违法操作指导、不预判法院判决、不替代执业律师出具正式法律文书。"""

def _cfg_int(name, default):
    """优先读 Flask 配置，其次环境变量"""
    try:
        from flask import current_app, has_app_context
        if has_app_context() and current_app.config.get(name) is not None:
            return int(current_app.config[name])
    except Exception:
        pass
    return int(os.getenv(name, default))


def call_llm_api(messages, api_key, base_url, model, timeout):
    """调用LLM API（密钥/端点由调用方从 Flask 配置读取后传入，生成器内不再读配置）"""
    if not api_key or api_key == 'your_api_key_here':
        raise Exception('AI服务未配置，请联系管理员设置LLM_API_KEY')

    url = f"{base_url}/chat/completions"

    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }

    data = {
        'model': model,
        'messages': messages,
        'stream': True,
        'temperature': 0.3,
        'max_tokens': 1024,
        'top_p': 0.6
    }

    response = requests.post(
        url,
        headers=headers,
        json=data,
        stream=True,
        timeout=timeout
    )
    
    response.raise_for_status()

    # 按「标点 / 长度 / 时间」三重条件合并后再下发，避免逐 token 推送造成前端高频重排
    chunker = TextChunker(max_chars=50, max_interval=0.5)

    for line in response.iter_lines():
        if not line:
            continue
        line_str = line.decode('utf-8')
        if not line_str.startswith('data: '):
            continue
        data_str = line_str[6:]
        if data_str == '[DONE]':
            tail = chunker.flush()
            if tail:
                yield tail
            break
        try:
            payload = json.loads(data_str)
            content = payload.get('choices', [{}])[0].get('delta', {}).get('content', '')
            if not content:
                continue
            for piece in chunker.feed(content):
                yield piece
        except json.JSONDecodeError:
            continue

    tail = chunker.flush()
    if tail:
        yield tail


def check_rate_limit(user_id):
    """
    检查用户限流（滑动窗口）
    实现见 app/utils/rate_limit.py：线程安全 + 过期键回收，可选 Redis 后端
    :return: (是否放行, 建议等待秒数)
    """
    limiter = get_limiter('ai_chat', limit=RATE_LIMIT_MAX_REQUESTS, window=RATE_LIMIT_WINDOW)
    decision = limiter.hit(f'user:{user_id}')
    return decision.allowed, decision.retry_after


def semantic_search(query, top_n=4):
    """
    语义召回（向量检索）

    性能要点：文档向量已离线预计算并落库，此处只算 1 次 query 向量，
    然后与进程内矩阵做一次矩阵乘，不再逐条调用 embedding 接口。
    """
    from app.services.embedding_service import semantic_query

    try:
        return semantic_query(query, doc_types=('case', 'knowledge'), top_n=top_n)
    except Exception as exc:  # EmbeddingError 等：明确降级，不静默
        logger.warning('语义召回不可用，本次仅使用全文检索: %s', exc)
        return []


def keyword_search(query, top_n=3):
    """
    关键词召回：MySQL FULLTEXT（ngram 分词）

    修复记录：
        旧实现用 LegalCase.facts.match(q) | LegalCase.judgment.match(q)，
        SQLAlchemy 会生成两个独立的 MATCH(facts) / MATCH(judgment) 子句，
        而实际索引是 (facts, judgment) 联合 FULLTEXT 索引，MySQL 直接报
        1191 Can't find FULLTEXT index matching the column list，
        异常被 except 吞掉后关键词召回长期为空。
        这里改为手写 MATCH(facts, judgment) AGAINST(...) 联合匹配；
        索引缺失（如 sqlite 测试库）时降级为 LIKE 模糊匹配。
    """
    from sqlalchemy import or_, text
    from app.models import LegalCase, LegalKnowledge

    results = []

    def _ft_to_similarity(ft_score):
        """把 MySQL FULLTEXT 原始相关性映射到 0.5~0.9（饱和函数，单调不减）"""
        try:
            ft = float(ft_score or 0)
        except (TypeError, ValueError):
            ft = 0.0
        if ft <= 0:
            return 0.5
        return round(min(0.9, 0.5 + ft / (ft + 10) * 0.4), 4)

    try:
        rows = db.session.execute(text("""
            SELECT id, case_number, title, case_type, facts,
                   MATCH(facts, judgment) AGAINST(:q) AS ft_score
            FROM legal_case
            WHERE MATCH(facts, judgment) AGAINST(:q)
            ORDER BY ft_score DESC
            LIMIT :limit
        """), {'q': query, 'limit': top_n}).fetchall()

        for row in rows:
            results.append({
                'type': '判例',
                'id': row[0],
                'title': row[2],
                'case_number': row[1],
                'case_type': row[3],
                'content': (row[4] or '')[:300],
                'similarity': _ft_to_similarity(row[5]),
            })

        knowledge_rows = db.session.execute(text("""
            SELECT id, title, category, content,
                   MATCH(title, content) AGAINST(:q) AS ft_score
            FROM legal_knowledge
            WHERE MATCH(title, content) AGAINST(:q)
            ORDER BY ft_score DESC
            LIMIT :limit
        """), {'q': query, 'limit': top_n}).fetchall()

        for row in knowledge_rows:
            results.append({
                'type': '法律知识',
                'id': row[0],
                'title': row[1],
                'category': row[2],
                'content': (row[3] or '')[:300],
                'similarity': _ft_to_similarity(row[4]),
            })

        return results

    except Exception as exc:
        # 索引不可用（sqlite / 未建索引）时降级为 LIKE 匹配，保证 RAG 不至于完全没有依据
        logger.warning('FULLTEXT 关键词召回不可用，降级为 LIKE 匹配: %s', str(exc)[:160])
        db.session.rollback()
        keyword = query.strip()[:20]
        if not keyword:
            return []

        like = f'%{keyword}%'
        for case in LegalCase.query.filter(
            or_(LegalCase.title.like(like), LegalCase.facts.like(like))
        ).limit(top_n).all():
            results.append({
                'type': '判例',
                'id': case.id,
                'title': case.title,
                'case_number': case.case_number,
                'case_type': case.case_type,
                'content': (case.facts or '')[:300],
                'similarity': 0.6,
            })

        for knowledge in LegalKnowledge.query.filter(
            or_(LegalKnowledge.title.like(like), LegalKnowledge.content.like(like))
        ).limit(top_n).all():
            results.append({
                'type': '法律知识',
                'id': knowledge.id,
                'title': knowledge.title,
                'category': knowledge.category,
                'content': (knowledge.content or '')[:300],
                'similarity': 0.6,
            })

        return results


def build_rag_context(query):
    """构建RAG参考上下文（语义召回 + 全文召回，按 id 去重后取 topN）"""
    try:
        semantic_results = semantic_search(query, top_n=4)
        keyword_results = keyword_search(query, top_n=3)

        combined = semantic_results + keyword_results

        seen_ids = set()
        unique_results = []
        for item in combined:
            item_key = f"{item['type']}_{item['id']}"
            if item_key not in seen_ids:
                seen_ids.add(item_key)
                unique_results.append(item)

        unique_results.sort(key=lambda x: x['similarity'], reverse=True)
        final_results = unique_results[:_cfg_int('RAG_MAX_CONTEXT', 7)]
        
        if not final_results:
            return None, []
        
        context_parts = []
        for idx, item in enumerate(final_results, 1):
            if item['type'] == '判例':
                context_parts.append(f"""参考资料{idx}【判例】
案号：{item.get('case_number', '')}
标题：{item['title']}
类型：{item.get('case_type', '')}
内容片段：{item['content']}""")
            else:
                context_parts.append(f"""参考资料{idx}【法律知识】
标题：{item['title']}
分类：{item.get('category', '')}
内容片段：{item['content']}""")
        
        context_text = '\n\n'.join(context_parts)
        return context_text, final_results
    
    except Exception as e:
        logger.error(f'Build RAG context error: {str(e)}')
        return None, []


RAG_SYSTEM_PROMPT = """

6. 回答必须基于以下参考资料，优先引用资料中的法条条款、判决结果和法律知识，禁止编造不存在的法律依据：
{rag_context}

7. 回答末尾必须添加「参考资料引用」章节，列出本次回答引用的所有参考资料来源（判例案号/知识标题），格式如下：
【参考资料引用】
- [判例] 案号：XXX，标题：XXX
- [法律知识] 标题：XXX

8. 若参考资料中没有相关内容，明确说明"根据现有参考资料无法回答该问题"，并给出通用法律建议。"""


def build_messages(history_messages, new_query, rag_context=None):
    """构建完整消息列表（支持RAG上下文）"""
    messages = []
    
    system_prompt = SYSTEM_PROMPT
    if rag_context:
        system_prompt += RAG_SYSTEM_PROMPT.format(rag_context=rag_context)
    
    messages.append({
        'role': 'system',
        'content': system_prompt
    })
    
    if history_messages:
        for msg in history_messages:
            if msg.get('role') in ['user', 'assistant']:
                messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })
    
    messages.append({
        'role': 'user',
        'content': new_query
    })
    
    return messages





@ai_chat_bp.route('/stream-chat', methods=['POST'])
def stream_chat():
    """SSE流式对话核心接口（支持RAG检索增强、图片和Word文档上传）"""
    # 鉴权放在 try 之外：未登录/过期应返回 401，而不是被通用异常兜底成 500
    user_info = get_current_user_claims()
    user_id = user_info['user_id']

    try:
        allowed, retry_after = check_rate_limit(user_id)
        if not allowed:
            return Result.error(f'提问过于频繁，请 {retry_after} 秒后再试', 429)
        
        logger.info(f'stream_chat: content_type={request.content_type}')
        
        if request.content_type and request.content_type.startswith('multipart/form-data'):
            logger.info('stream_chat: 检测到multipart/form-data格式')
            messages = json.loads(request.form.get('messages', '[]'))
            new_query = request.form.get('new_query', '')
            
            file_paths = []
            extracted_docs = []  # Word 文档抽取出的正文，供 AI 分析
            if 'files' in request.files:
                uploaded_files = request.files.getlist('files')
                logger.info(f'stream_chat: 收到{len(uploaded_files)}个文件')
                for file in uploaded_files:
                    if file and file.filename:
                        logger.info(f'stream_chat: 处理文件: {file.filename}')
                        file_path = save_upload_file(file)
                        if file_path:
                            file_paths.append(file_path)
                            logger.info(f'stream_chat: 文件保存成功: {file_path}')
                            if file_path.rsplit('.', 1)[-1].lower() == 'docx':
                                doc_text = extract_docx_text(file_path)
                                if doc_text:
                                    extracted_docs.append(doc_text)
                                    logger.info(f'stream_chat: Word 正文抽取成功，长度 {len(doc_text)}')
                        else:
                            logger.error(f'stream_chat: 文件保存失败: {file.filename}')
            else:
                logger.info('stream_chat: request.files中没有files字段')
        else:
            data = request.get_json()
            messages = data.get('messages', [])
            new_query = data.get('new_query', '')
            file_paths = data.get('file_paths', []) or []
            extracted_docs = []
        
        if not new_query.strip() and not file_paths:
            return Result.error('请输入问题内容或上传文件', 400)
        
        content_with_files = new_query
        if file_paths:
            attachment_parts = ['\n\n【上传附件】' + '、'.join(file_paths)]
            if extracted_docs:
                attachment_parts.append('\n\n【Word 文档正文（供分析）】\n' + '\n\n---\n\n'.join(extracted_docs))
            image_exts = {'png', 'jpg', 'jpeg', 'gif', 'bmp'}
            if any(f.rsplit('.', 1)[-1].lower() in image_exts for f in file_paths):
                attachment_parts.append('\n\n【说明】图片附件仅作存档与查看，暂未做文字识别（OCR），如需分析图片内容请以文字补充说明。')
            content_with_files = new_query + ''.join(attachment_parts)
        
        rag_context, rag_sources = build_rag_context(content_with_files)
        
        full_messages = build_messages(messages, content_with_files, rag_context)
        
        user_record = AiChatRecord(
            user_id=user_id,
            role='user',
            content=content_with_files,
            file_paths=json.dumps(file_paths) if file_paths else None,
            create_time=datetime.now()
        )
        db.session.add(user_record)
        db.session.commit()
        
        # 捕获当前 app：SSE 生成器在响应流式发送时已脱离请求上下文，
        # 落库需要显式 app_context()，复用当前 app 而非重建 create_app()。
        app_instance = current_app._get_current_object()
        ai_response_content = ''

        # LLM 配置在进入生成器前读取（生成器运行时已脱离应用上下文，读不到 current_app.config）
        llm_cfg = {
            'api_key': app_instance.config.get('LLM_API_KEY', ''),
            'base_url': app_instance.config.get('LLM_BASE_URL', 'https://api.deepseek.com/v1'),
            'model': app_instance.config.get('LLM_MODEL', 'deepseek-chat'),
            'timeout': app_instance.config.get('LLM_TIMEOUT', 60),
        }

        def generate():
            nonlocal ai_response_content
            try:
                for chunk in call_llm_api(full_messages, **llm_cfg):
                    ai_response_content += chunk
                    yield f'data: {json.dumps({"content": chunk, "status": "streaming"})}\n\n'
                
                # 生成器运行在请求上下文之外，落库需显式 app_context()；
                # 复用捕获的 app 实例（而非重建 create_app()）。
                try:
                    with app_instance.app_context():
                        ai_record = AiChatRecord(
                            user_id=user_id,
                            role='ai',
                            content=ai_response_content,
                            create_time=datetime.now()
                        )
                        db.session.add(ai_record)
                        db.session.commit()
                    logger.info(f'AI response saved: user_id={user_id}, content_length={len(ai_response_content)}')
                except Exception as e:
                    logger.error(f'Save AI record error: {str(e)}')
                
                source_info = []
                for source in rag_sources:
                    if source['type'] == '判例':
                        source_info.append({
                            'type': '判例',
                            'case_number': source.get('case_number', ''),
                            'title': source['title']
                        })
                    else:
                        source_info.append({
                            'type': '法律知识',
                            'title': source['title']
                        })
                
                yield f'data: {json.dumps({"content": "", "status": "completed", "sources": source_info, "file_paths": file_paths})}\n\n'
                return
                
            except requests.exceptions.Timeout:
                yield f'data: {json.dumps({"content": "AI服务超时，请稍后再试", "status": "error"})}\n\n'
            except requests.exceptions.RequestException as e:
                logger.error(f'LLM API error: {str(e)}')
                yield f'data: {json.dumps({"content": "AI服务暂时不可用，请稍后再试", "status": "error"})}\n\n'
            except Exception as e:
                import traceback
                logger.error(f'Stream chat error: {str(e)}')
                logger.error(traceback.format_exc())
                yield f'data: {json.dumps({"content": "服务异常，请稍后再试", "status": "error"})}\n\n'
        
        response = Response(generate(), content_type='text/event-stream')
        return response
    
    except Exception as e:
        logger.error(f'Stream chat exception: {str(e)}')
        return Result.error('服务异常，请稍后再试', 500)


@ai_chat_bp.route('/chat/history', methods=['GET'])
def get_chat_history():
    """分页查询历史问答记录（按时间升序完整返回）"""
    # 鉴权放在 try 之外，未登录返回 401 而非 500
    user_info = get_current_user_claims()
    user_id = user_info['user_id']
    user_role = user_info['role']

    try:
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 100))
        
        query = AiChatRecord.query
        
        if user_role != 'admin':
            query = query.filter_by(user_id=user_id)
        
        total = query.count()
        
        records = query.order_by(AiChatRecord.create_time.asc()) \
                       .offset((page - 1) * page_size) \
                       .limit(page_size) \
                       .all()
        
        result = []
        for record in records:
            item = {
                'id': record.id,
                'user_id': record.user_id,
                'role': record.role,
                'content': record.content,
                'create_time': record.create_time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            if user_role == 'admin':
                from app.models.user import User
                user = User.query.filter_by(id=record.user_id).first()
                if user:
                    item['user_account'] = user.username
            
            result.append(item)
        
        return Result.page_success(result, total, page, page_size)
    
    except Exception as e:
        logger.error(f'Get chat history error: {str(e)}')
        return Result.error('获取历史记录失败', 500)


@ai_chat_bp.route('/chat/clear', methods=['DELETE'])
def clear_chat_history():
    """清空当前用户全部AI对话"""
    # 鉴权放在 try 之外，未登录返回 401 而非 500
    user_info = get_current_user_claims()
    user_id = user_info['user_id']

    try:
        AiChatRecord.query.filter_by(user_id=user_id).delete()
        db.session.commit()
        
        return Result.success(msg='清空成功')
    
    except Exception as e:
        db.session.rollback()
        logger.error(f'Clear chat history error: {str(e)}')
        return Result.error('清空失败', 500)
