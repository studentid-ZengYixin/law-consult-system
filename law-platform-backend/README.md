# 在线法律咨询平台 - 后端服务

## 一、项目简介

在线法律咨询平台后端服务基于 Flask 框架开发，为用户提供法律咨询、律师匹配、案件委托、判例检索、法律知识、AI智能问答等核心功能。系统支持用户与律师实时咨询、在线委托案件，并提供基于 **MySQL 全文索引 + ngram 中文分词** 的相似判例智能匹配功能，以及基于 **DeepSeek 大模型** 的AI法律问答功能，帮助用户快速获取法律建议。

**核心亮点：**
- AI智能问答：基于DeepSeek大模型的SSE流式对话，支持RAG检索增强和文件上传
- RAG检索增强：自动引用相关判例和法律知识作为AI回复的参考依据
- 文件上传支持：AI问答支持 Word 文档正文抽取分析、图片上传（存档查看）
- 基于 MySQL FULLTEXT 索引 + ngram 中文分词实现中文判例和法律知识全文检索
- 四层加权相似度算法：关键词匹配(20%) + 语义余弦(40%) + 案情要素(10%) + FULLTEXT(30%)
- 两步式相似匹配：FULLTEXT 粗筛 TOP100 + 内存加权精排，大数据量仍保持流畅
- 长文本智能关键词提取，提升相似匹配准确度
- 后端启动自动检查并创建 FULLTEXT 索引，部署零成本
- 严格的三角色权限体系：用户 / 律师 / 管理员，各司其职
- 统一响应格式、全局异常处理、完善的参数校验
- 待办信息统计：律师端和用户端首页统计数据
- 管理员可查看全平台AI问答记录

## 二、技术栈清单

| 依赖包 | 版本 | 说明 |
|--------|------|------|
| Flask | 2.3.3 | Web 框架 |
| Flask-SQLAlchemy | 3.1.1 | ORM 框架 |
| Flask-JWT-Extended | 4.5.3 | JWT 鉴权组件 |
| flask-cors | 4.0.0 | 跨域处理 |
| PyMySQL | 1.1.0 | MySQL 数据库驱动 |
| bcrypt | 4.0.1 | 密码加密 |
| python-dotenv | 1.0.0 | 环境变量管理 |
| Pillow | 10.1.0 | 图片处理 |
| Werkzeug | 2.3.7 | 文件上传校验 |
| requests | 2.31.0 | HTTP请求库（调用DeepSeek API） |

## 三、环境要求

1. **Python 3.9 及以上**
2. **MySQL 5.7 / 8.0**
3. **必须开启 ngram 全文分词插件**
4. **DeepSeek API Key**（AI问答功能需要）

## 四、MySQL 前置配置

### 4.1 开启 ngram 中文分词插件

ngram 是 MySQL 内置的中文分词解析器，是实现中文全文检索的必要条件。

**Windows 配置步骤：**

1. 找到 MySQL 配置文件 `my.ini`（通常位于 MySQL 安装目录下）
2. 在 `[mysqld]` 节点下添加以下配置：
   ```ini
   [mysqld]
   ngram_token_size=2
   ```
3. 保存配置文件
4. 重启 MySQL 服务

**Linux/macOS 配置步骤：**

1. 找到 MySQL 配置文件 `my.cnf`（通常位于 `/etc/my.cnf` 或 `/usr/local/etc/my.cnf`）
2. 在 `[mysqld]` 节点下添加：
   ```ini
   [mysqld]
   ngram_token_size=2
   ```
3. 保存配置文件
4. 重启 MySQL 服务

**验证命令：**

```sql
SHOW VARIABLES LIKE 'ngram_token_size';
```

若返回 `ngram_token_size | 2`，表示配置成功。

### 4.2 创建数据库

执行初始化脚本会自动创建 `law_platform` 数据库，字符集为 `utf8mb4`。

也可手动执行以下命令创建：

```sql
CREATE DATABASE law_platform
DEFAULT CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

## 五、DeepSeek API 配置

### 5.1 获取 API Key

1. 访问 DeepSeek 官网：https://platform.deepseek.com/
2. 注册账号并登录
3. 在 API Keys 页面创建新的 API Key
4. 复制 API Key 用于配置

### 5.2 配置环境变量

在后端目录创建 `.env` 文件，配置以下内容：

```env
# DeepSeek API 配置
LLM_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
LLM_TIMEOUT=60

# 向量化配置（RAG 检索用）
# local = 本地 ngram 词法向量（零依赖、零成本，开箱可用，但属词法级）
# openai = 任意 OpenAI 兼容 /embeddings 接口（生产配置 bge-m3）
EMBEDDING_PROVIDER=local
EMBEDDING_DIM=256
# 切换 bge-m3 示例（硅基流动，1024 维）：
# EMBEDDING_PROVIDER=openai
# EMBEDDING_DIM=1024
# EMBEDDING_MODEL=BAAI/bge-m3
# EMBEDDING_BASE_URL=https://api.siliconflow.cn/v1
# EMBEDDING_API_KEY=sk-xxx

# RAG 配置
# 阈值不配则按 provider 默认：local 0.12 / 远程 0.5
RAG_SIMILARITY_THRESHOLD=0.12
RAG_MAX_CONTEXT=7
RAG_ROUGH_TOP=20
RAG_RRF_K=60

# 安全配置（生产环境务必替换为随机值并注入，勿提交真实密钥）
SECRET_KEY=随机值
JWT_SECRET_KEY=随机值
# DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/law_platform?charset=utf8mb4

# 限流配置（可选，留空则使用进程内滑动窗口）
# REDIS_URL=redis://127.0.0.1:6379/0
RATE_LIMIT_ENABLED=1
# 仅当部署在 Nginx 等反代之后才开启，否则伪造 X-Forwarded-For 可绕过限流
TRUST_PROXY_HEADERS=0
```

**参数说明：**
- `LLM_API_KEY`: DeepSeek API密钥，必填
- `LLM_BASE_URL`: API基础URL，默认为DeepSeek官方地址
- `LLM_MODEL`: 对话模型，推荐使用 deepseek-chat
- `LLM_TIMEOUT`: API请求超时时间（秒），默认60
- `EMBEDDING_PROVIDER`: 向量化实现，`local`（默认，词法级）或 `openai`（兼容接口）
- `EMBEDDING_DIM`: 向量维度，`local` 默认 256；切换 provider 或维度后需重建向量表
- `RAG_SIMILARITY_THRESHOLD`: 召回阈值，默认按 provider 区分（local 0.12 / 远程 0.5）
- `RAG_MAX_CONTEXT`: 最大引用上下文数量
- `REDIS_URL`: 配置后限流切换为 Redis 实现，多进程/多实例共享计数
- `SECRET_KEY` / `JWT_SECRET_KEY`: 会话与 JWT 签名密钥，生产环境必须替换为随机值
- `DATABASE_URL`: 数据库连接串，缺省使用 config.py 里的本地开发默认值
- `TRUST_PROXY_HEADERS`: 是否信任反向代理注入的 `X-Forwarded-For`（默认 0 关闭；仅部署在 Nginx 等反代之后才开启，否则可被伪造绕过限流）

> 注意：DeepSeek 官方**不提供 /embeddings 接口**。早期版本把 `EMBEDDING_MODEL`
> 配成 `deepseek-embed`，每次检索都会 404 并被 `except` 静默吞掉，导致语义召回
> 长期为空且没有任何报错。现已改为 provider 抽象 + 显式异常，见第十八章。

## 六、项目启动步骤

### 步骤1：安装依赖

```bash
cd law-platform-backend
pip install -r requirements.txt
```

### 步骤2：配置数据库

确保 MySQL 服务已启动，并确认 `app/config.py` 中的数据库连接信息正确：

```python
SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:123456@127.0.0.1:3306/law_platform?charset=utf8mb4'
```

若密码不同，请修改 `root:123456` 部分。

### 步骤3：初始化数据库

```bash
python init_db.py
```

该脚本会自动：
- 创建 `law_platform` 数据库（如不存在）
- 创建所有数据表（InnoDB 引擎、utf8mb4 字符集）
- 创建 FULLTEXT 全文索引（ngram 分词器）
- 插入测试数据（用户账号、律师账号、判例、知识库等）

**测试账号：**

| 角色 | 用户名 | 密码 | 说明 |
|------|--------|------|------|
| 管理员 | admin | 123456 | 系统管理、数据统计、查看全平台AI问答 |
| 律师 | zhangmin | 123456 | 张敏，合同纠纷领域 |
| 律师 | wangli | 123456 | 王丽，劳动争议领域 |
| 律师 | zhaofeng | 123456 | 赵峰，交通事故领域 |
| 律师 | chenyu | 123456 | 陈雨，婚姻家庭领域 |
| 律师 | liqiang | 123456 | 李强，刑事辩护领域 |
| 律师 | wanghao | 123456 | 王浩，刑事辩护领域 |
| 律师 | gemingyuan | 123456 | 葛明远，交通事故纠纷领域 |
| 律师 | muzhenbang | 123456 | 穆振邦，企业法律顾问领域 |
| 普通用户 | user1 | 123456 | 普通用户账号 |
| 普通用户 | lisi | 123456 | 李四，测试用户 |

### 步骤4：启动服务

```bash
python run.py
```

> 💡 **注意**：`run.py` 启动时会**自动检查并创建 FULLTEXT 全文索引**，即使跳过 init_db.py 直接启动也能正常使用全文检索功能。

### 快捷启动方式

项目根目录提供一键启动脚本：

- **一键启动**：双击 `start.bat`（Windows）或运行 `./start.bat`
- **一键停止**：双击 `stop.bat`（Windows）或运行 `./stop.bat`
- **VS Code 快捷键**：按 `Ctrl + Shift + B` 选择启动/停止任务

服务启动后访问地址：`http://127.0.0.1:5000`

## 七、接口文档

### 7.1 认证模块 /api/auth

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/auth/register | POST | 用户注册 | 匿名 |
| /api/auth/login | POST | 用户登录 | 匿名 |
| /api/auth/info | GET | 获取当前用户信息 | 登录 |
| /api/auth/profile | PUT | 修改个人信息 | 登录 |
| /api/auth/password | PUT | 修改密码 | 登录 |

### 7.2 律师模块 /api/lawyer

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/lawyer/list | GET | 律师列表分页查询 | 匿名 |
| /api/lawyer/detail/<id> | GET | 律师详情查询 | 匿名 |
| /api/lawyer/fields | GET | 执业领域列表 | 匿名 |
| /api/lawyer/update/<id> | PUT | 编辑律师信息 | 律师/管理员 |
| /api/lawyer/delete/<id> | DELETE | 删除律师 | 管理员 |

### 7.3 咨询模块 /api/consult

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/consult/session/create | POST | 创建咨询会话 | 用户 |
| /api/consult/message/send | POST | 发送咨询消息 | 登录 |
| /api/consult/message/list | GET | 获取消息列表 | 登录 |
| /api/consult/session/list | GET | 我的会话列表 | 登录 |
| /api/consult/admin/session/list | GET | 全平台会话列表 | 管理员 |
| /api/consult/admin/message/list | GET | 全平台消息列表 | 管理员 |
| /api/consult/session/close/<id> | PUT | 结束会话 | 登录 |

### 7.4 委托模块 /api/contract

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/contract/create | POST | 发起委托 | 用户 |
| /api/contract/handle/<id> | PUT | 处理委托 | 律师 |
| /api/contract/status/<id> | PUT | 更新委托状态 | 律师 |
| /api/contract/cancel/<id> | PUT | 取消委托 | 用户 |
| /api/contract/upload/<id> | POST | 上传合同 | 律师 |
| /api/contract/list | GET | 委托列表 | 登录 |
| /api/contract/detail/<id> | GET | 委托详情 | 登录 |
| /api/contract/mark-progress-read | PUT | 标记委托进展已读 | 用户 |

### 7.5 案例模块 /api/case

| 接口 | 方法 | 说明 | 权限 | 备注 |
|------|------|------|------|------|
| /api/case/types | GET | 案件类型列表 | 匿名 | 返回 10 种案件类型 |
| /api/case/search | GET | 关键词全文检索 | 匿名 | FULLTEXT 索引，支持 keyword/case_type 筛选 |
| /api/case/similar | POST | 相似判例推荐 | 匿名 | 四层加权算法，返回相似度 0-100 |
| /api/case/detail/<id> | GET | 判例详情 | 匿名 | |
| /api/case/update | PUT | 编辑判例 | 管理员 | |
| /api/case/delete/<id> | DELETE | 删除判例 | 管理员 | |
| /api/case/knowledge | GET | 法律知识库检索 | 匿名 | FULLTEXT索引，支持分类筛选和搜索 |
| /api/case/knowledge/detail/<id> | GET | 知识详情 | 匿名 | |
| /api/case/knowledge/add | POST | 添加知识 | 管理员 | |
| /api/case/knowledge/update | PUT | 编辑知识 | 管理员 | |
| /api/case/knowledge/delete/<id> | DELETE | 删除知识 | 管理员 | |

**相似推荐请求参数：**
```json
{
  "content": "原告因被告违反劳动合同约定拖欠工资",
  "case_type": "劳动争议",
  "top_n": 5
}
```

**相似推荐返回字段：**
- `similarity_score`: 总相似度（0-100）
- `keyword_score`: 关键词匹配分
- `semantic_score`: 语义余弦分
- `element_score`: 案情要素分
- `fulltext_score`: 全文检索分
- `ft_score`: MySQL FULLTEXT 原始分数

### 7.6 AI问答模块 /api/ai

| 接口 | 方法 | 说明 | 权限 | 备注 |
|------|------|------|------|------|
| /api/ai/stream-chat | POST | SSE流式对话 | 登录 | 支持文件上传、RAG检索增强 |
| /api/ai/chat/history | GET | 问答历史记录 | 登录 | 管理员可查看全平台记录 |
| /api/ai/chat/clear | DELETE | 清空问答历史 | 登录 | 仅清空当前用户历史 |

#### 7.6.1 流式对话接口详解

**请求方式1：JSON格式（无文件上传）**

```
POST /api/ai/stream-chat
Content-Type: application/json
Authorization: Bearer <token>

{
  "messages": [
    {"role": "user", "content": "之前的提问"},
    {"role": "ai", "content": "之前的回复"}
  ],
  "new_query": "我的新问题"
}
```

**请求方式2：multipart/form-data（文件上传）**

```
POST /api/ai/stream-chat
Content-Type: multipart/form-data
Authorization: Bearer <token>

messages: [{"role": "user", "content": "..."}]
new_query: "请分析这份合同文件"
files: [文件1, 文件2, ...]
```

**请求参数说明：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| messages | array | 否 | 历史对话记录，用于保持上下文 |
| new_query | string | 是 | 当前用户提问内容 |
| files | file[] | 否 | 上传的图片或Word文档，最多支持多个文件 |

**文件上传限制：**
- 支持格式：png, jpg, jpeg, gif, bmp, doc, docx
- 单文件大小：最大10MB
- 文件保存路径：`uploads/ai_chat/YYYY/MM/`

**响应格式（SSE流式）：**

```
data: {"content": "AI回复的", "status": "streaming"}
data: {"content": "第一个片段", "status": "streaming"}
data: {"content": "...", "status": "streaming"}
data: {"content": "", "status": "completed", "sources": [...], "file_paths": [...]}
```

**响应字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| content | string | AI回复的内容片段 |
| status | string | 状态：streaming（流式传输中）或 completed（完成） |
| sources | array | RAG引用来源列表（判例和知识库） |
| file_paths | array | 用户上传的文件路径列表 |

**sources 引用来源结构：**

```json
{
  "sources": [
    {
      "type": "case",
      "id": 1,
      "title": "劳动合同纠纷案例",
      "case_number": "(2023)沪01民终123号",
      "similarity": 0.85
    },
    {
      "type": "knowledge",
      "id": 5,
      "title": "劳动争议仲裁流程",
      "category": "劳动争议"
    }
  ]
}
```

#### 7.6.2 问答历史接口

```
GET /api/ai/chat/history?page=1&page_size=10
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "list": [
      {
        "id": 1,
        "user_id": 10,
        "user_name": "user1",
        "role": "user",
        "query": "劳动合同到期不续签有补偿吗？",
        "answer": "根据《劳动合同法》...",
        "sources": [...],
        "file_paths": ["ai_chat/2026/06/abc.docx"],
        "created_at": "2026-06-28 10:30:00"
      }
    ],
    "total": 50,
    "page": 1,
    "page_size": 10
  }
}
```

**管理员权限：**
- 管理员调用此接口可查看所有用户的问答记录
- 普通用户/律师只能查看自己的问答记录

#### 7.6.3 清空问答历史接口

```
DELETE /api/ai/chat/clear
Authorization: Bearer <token>
```

**响应示例：**

```json
{
  "code": 200,
  "msg": "问答历史已清空",
  "data": null
}
```

### 7.7 统计模块 /api/stats

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/stats/overview | GET | 咨询数据概览 | 管理员 |
| /api/stats/case-type | GET | 案件类型分布 | 管理员 |
| /api/stats/consult-trend | GET | 咨询趋势统计 | 管理员 |
| /api/stats/lawyer-field | GET | 律师领域分布 | 管理员 |
| /api/stats/entrust-status | GET | 委托状态分布 | 管理员 |
| /api/stats/lawyer-home | GET | 律师首页统计 | 律师 |
| /api/stats/lawyer-income | GET | 律师收益统计 | 律师 |
| /api/stats/user-home | GET | 用户首页统计 | 用户 |

## 八、项目结构

```
law-platform-backend/
├── run.py                  # 项目启动入口（自动初始化 FULLTEXT 索引）
├── init_db.py              # 数据库初始化脚本（建表+测试数据+全文索引）
├── requirements.txt        # 全量依赖清单
├── .env                    # 环境变量配置（DeepSeek API Key等）
├── .gitignore              # Git忽略文件
├── uploads/                # 上传文件目录
│   ├── ai_chat/            # AI问答上传文件
│   ├── consult/            # 咨询消息文件
│   ├── contract/           # 合同文件
│   └── avatar/             # 用户头像
├── migrate_add_file_paths.py # 数据库迁移：添加file_paths字段
├── migrate_add_lawyer_read.py # 数据库迁移：添加律师已读字段
└── app/
    ├── __init__.py         # Flask应用工厂
    ├── config.py           # 全局配置类（数据库、JWT、LLM等）
    ├── utils/
    │   ├── response.py     # 统一响应封装
    │   ├── exception.py    # 全局异常处理
    │   └── auth_decorator.py # 角色权限装饰器
    ├── models/
    │   ├── __init__.py     # 模型统一导出
    │   ├── user.py         # 用户、律师详情模型
    │   ├── consult.py      # 咨询会话、消息模型
    │   ├── contract.py     # 案件委托模型
    │   ├── case.py         # 判例、知识库模型
    │   └── ai_chat.py      # AI聊天记录模型
    ├── routes/
    │   ├── __init__.py     # 路由蓝图表
    │   ├── auth.py         # 认证路由
    │   ├── lawyer.py       # 律师路由
    │   ├── consult.py      # 咨询路由
    │   ├── contract.py     # 委托路由
    │   ├── case.py         # 案例路由（全文检索+相似匹配）
    │   ├── stats.py        # 统计路由
    │   └── ai_chat.py      # AI问答路由（SSE流式+文件上传）
    └── services/           # 业务逻辑层目录
```

## 九、AI问答技术详解

### 9.1 SSE流式响应

AI问答采用 Server-Sent Events (SSE) 技术实现流式响应，让用户实时看到AI回复内容，提升用户体验。

**实现原理：**
- 后端使用 Flask 的 `Response` 对象，设置 `mimetype='text/event-stream'`
- 使用生成器函数逐步返回AI回复内容
- 前端通过 EventSource API 接收流式数据

**代码示例：**

```python
def generate_stream():
    for chunk in llm_response:
        yield f"data: {json.dumps({'content': chunk, 'status': 'streaming'})}\n\n"
    yield f"data: {json.dumps({'content': '', 'status': 'completed', 'sources': sources})}\n\n"

return Response(generate_stream(), mimetype='text/event-stream')
```

### 9.2 RAG检索增强

AI回复时会自动检索相关的判例和法律知识作为参考依据，提高回复的专业性和准确性。

**检索流程（chunk 级 + 混合召回 + RRF + 规则精排）：**
1. 对用户提问做一次向量化（**只算 query 一次**，不再逐条调用远端接口）
2. 与 `doc_embedding` 缓存表中已落库的**块向量**做矩阵点积（numpy 加速，进程内矩阵缓存 TTL 300s）
3. 同时用 ngram FULLTEXT 做关键词召回，两路各取 top20（`RAG_ROUGH_TOP`）
4. **RRF 倒数排名融合**：`score = Σ 1/(60 + rank)`，只比排名不比原始分数，规避「余弦 vs 全文分数」不同源的问题
5. **规则特征精排**：RRF 分 / query 覆盖率 / 标题命中 / 长度惩罚线性加权，取前 7 条
6. 上下文 + 用户提问一起发给大模型

> 为什么必须 RRF：语义分是余弦（local 实测 0.19~0.60），全文分被饱和函数映射到 0.5~0.9，
> 直接比较会让全文条目系统性压过语义条目。旧实现按分数混排 + 去重保留先出现项，
> 实测融合后 MRR 从单路 0.97 掉到 0.61，改 RRF 后恢复。

**检索配置：**
- `EMBEDDING_PROVIDER` / `EMBEDDING_DIM`: 向量化实现与维度
- `RAG_SIMILARITY_THRESHOLD`: 相似度阈值（不配则按 provider 默认：local 0.12 / 远程 0.5）
- `RAG_MAX_CONTEXT`: 最大引用数量，默认 7 条（召回率报 Hit@7 即与此对齐）
- `RAG_ROUGH_TOP`: 精排前候选池大小，默认 20
- `RAG_RRF_K`: RRF 平滑常数，默认 60

**向量缓存（`doc_embedding` 表，chunk 级）：**

| 字段 | 说明 |
|------|------|
| `doc_type` / `doc_id` / `chunk_index` | 文档类型（case / knowledge）、主键、文档内块序号 |
| `chunk_text` | 块原文，命中后直接用于构造上下文，不回查业务表截断 |
| `model` / `dim` | 产生向量的模型标识与维度，换模型即互不干扰 |
| `text_hash` | 块文本指纹，内容没变则跳过重建（增量更新） |
| `vector` | float32 二进制向量（BLOB） |

唯一键 `(doc_type, doc_id, chunk_index, model)`。表结构从文档级升级到 chunk 级时做了幂等迁移（自动补列、替换唯一键，不破坏已有库）。

**自适应分块：** 文档不超过 400 字整篇作为一块；长文档按段落切、超长段落再按句末标点切，相邻块保留 50 字重叠。判例的事实描述多为百字级，因此大多保持单块，避免切碎语义。

**离线构建：**
```bash
python scripts/build_embeddings.py --force --doc-types case,knowledge
```
真实库实测：119 篇文档 → **213 块**（判例 49 篇全部单块、知识 70 篇切成 164 块）；
本地哈希 provider 构建 0.64s，bge-m3 远程构建 10.9s；二次执行按 `text_hash` 全部跳过。

**评测：** `scripts/eval_rag.py`，合成集 98 条 + 真人问法 20 条，输出 `docs/RAG召回评测.md`。

**相似度算法说明（两套，用途不同，勿混淆）：**

- **相似判例推荐**（`/api/case/similar`）：全文粗筛 + 四层加权精排，
  `keyword*0.20 + semantic*0.40 + element*0.10 + fulltext*0.30`
  （权重可用 `SIMILARITY_WEIGHTS` 环境变量覆盖），semantic 层为 case.py 内的
  字符 n-gram 余弦相似度（本地计算、零依赖）。
- **AI 问答 RAG 召回**（`/api/ai/stream-chat`）：走 `embedding_service` 向量检索
  （local 为 n-gram 哈希向量 / openai 为真实语义向量）+ FULLTEXT 关键词召回，
  按 id 去重取 topN 拼进提示词。两者不是同一套实现。

### 9.3 文件上传处理

AI问答支持上传图片和 Word 文档：`.docx` 正文会被抽取（`python-docx`）并送入 AI
分析；`.doc` 旧格式与图片仅存档查看（暂未做 OCR）。

**文件处理流程：**
1. 前端通过 multipart/form-data 上传文件
2. 后端验证文件类型和大小
3. 文件保存到 `uploads/ai_chat/YYYY/MM/` 目录
4. `.docx` 自动抽取正文拼入提示词；文件路径存入 `file_paths` 字段
5. 返回文件路径给前端用于预览和下载

**文件类型限制：**
```python
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'bmp', 'doc', 'docx'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
```

### 9.4 合规边界

AI 对话的合规边界由系统提示词约束（仅答七类法律问题、不提供违法操作指导、
不替代律师出具文书），不再做关键词黑名单过滤——早期版本的关键词黑名单会把
「诈骗、洗钱、偷税」等刑事咨询常见话题误判为违禁词，已移除。

## 十、判例检索技术详解

### 10.1 全文索引架构

系统基于 **MySQL FULLTEXT 索引 + ngram 中文分词器** 实现高效的法律判例检索。

**索引信息：**
- 索引名称：`ft_case_content` / `idx_legal_case_fulltext`
- 索引字段：`facts`（案情）+ `judgment`（判决正文）
- 分词器：ngram（`ngram_token_size=2`）
- 自动初始化：`init_db.py` 和 `run.py` 启动时自动检查并创建

**两种检索模式对比：**

| 模式 | 接口 | 算法 | 展示 | 适用场景 |
|------|------|------|------|----------|
| 关键词检索 | `/api/case/search` | FULLTEXT MATCH AGAINST | 按相关性排序，无百分比 | 快速筛选、关键词查询 |
| 相似推荐 | `/api/case/similar` | 全文粗筛 + 四层加权精排 | 相似度百分比 0-100% | 案情匹配、类案推荐 |

### 10.2 四层加权相似度算法

相似推荐采用 **四层加权** 计算相似度。权重来自 `docs/评测报告.md` 的网格搜索，
可用 `WEIGHT_KEYWORD` / `WEIGHT_SEMANTIC` / `WEIGHT_ELEMENT` / `WEIGHT_FULLTEXT`
环境变量或 Flask 配置 `SIMILARITY_WEIGHTS` 覆盖，改权重不需要改代码：

```
总分 = keyword_score * 0.20 + semantic_score * 0.40 + element_score * 0.10 + fulltext_score * 0.30
```

| 维度 | 权重 | 计算方式 | 说明 |
|------|------|----------|------|
| 关键词匹配 | 20% | 法律关键词交集 / 并集 | 匹配法律专业术语 |
| 语义余弦 | 40% | 向量余弦（local ngram / 远程 embedding） | 文本整体语义相似性 |
| 案情要素 | 10% | 当事人/金额/时间等要素匹配 | 案件核心要素匹配 |
| FULLTEXT | 30% | MySQL 全文相关性分数经饱和函数归一化 | 数据库级相关性 |

**为什么是这四个数（可复现）：**

| 方案 | R@10 | NDCG@10 | 难样本 NDCG@10 |
|------|------|---------|----------------|
| 经验基线 0.35/0.35/0.15/0.15 | 0.990 | 0.930 | 0.860 |
| 网格最优 0.20/0.40/0.05/0.35 | 1.000 | 0.979 | 0.957 |
| **当前默认 0.20/0.40/0.10/0.30** | 1.000 | 0.978 | 0.957 |

评测集为 49 条真实判例 × 2 条合成查询（易/难），难样本做过同义替换与数字抹除。
评测脚本：`python scripts/eval_similarity.py --top 15 --apply`，完整报告见 `docs/评测报告.md`。

### 10.3 两步式相似匹配（性能优化）

为解决全表遍历计算相似度的性能问题，采用两步式策略：

**第一步：粗筛（数据库层）**
- 使用 FULLTEXT 索引快速筛选 TOP `SIMILARITY_ROUGH_TOP_K`（默认 100）相关案例
- 支持 case_type 案由前置过滤
- 长文本自动提取法律关键词后再查询

**第二步：精排（内存计算）**
- 仅对粗筛后的 100 条数据执行四层加权算法
- 保留每条得分溯源依据（`keyword_score` / `semantic_score` / `element_score` / `fulltext_score` 全部返回）
- 返回 top_n 条最相似结果

**实测性能（影子表 20000 行，`scripts/bench_search.py`）：**

| 场景 | P50 | P95 / 均值 | 说明 |
|------|-----|-----------|------|
| `LIKE '%kw%'` 全表扫描 | 36.34 ms | 45.10 ms | 无法用索引，逐行匹配 |
| `MATCH ... AGAINST`（ngram） | 2.01 ms | 9.53 ms | 走倒排索引 |
| 全表逐条打分（2000 行） | — | 430.8 ms | 耗时随行数线性增长 |
| 全表逐条打分（8000 行） | — | 1730.4 ms | 4.0× 于 2000 行 |
| 两步式（粗筛 100 + 精排） | — | 291.9 ms | 候选集恒定，与总量基本无关 |

**结论：关键词检索 FULLTEXT 相对 LIKE 快 18.1×（P50）；相似推荐必须保留 FULLTEXT 粗筛，
因为全表打分在 8000 行时已达 1.7s，且随数据量线性增长。**完整数据见 `docs/性能压测报告.md`。

### 10.4 长文本智能处理

当输入案情超过 10 字时，自动提取法律关键词进行 FULLTEXT 查询：

- 关键词库：10 大类法律关键词（合同纠纷、劳动争议、交通事故等）
- 提取逻辑：在输入文本中匹配预设法律术语
- 查询构造：取前 10 个匹配关键词，空格分隔后用于 FULLTEXT 查询

### 10.5 降级机制

若 FULLTEXT 索引创建失败（如 MySQL 未配置 ngram），系统自动降级：
- 关键词检索：回退到 LIKE 模糊查询
- 相似推荐：全表遍历计算相似度
- 日志输出降级提示，不影响核心功能使用

> 降级前必须 `db.session.rollback()`：失败的 SQL 会让当前事务进入 aborted 状态，
> 不 rollback 直接执行降级查询会抛 `PendingRollbackError`，把「可降级」变成「500」。
> 这个坑在 sqlite 单测里暴露得很直接，已修复（`app/routes/case.py`）。

## 十一、统一响应格式

所有接口返回统一 JSON 格式：

**成功响应：**
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": { ... }
}
```

**分页响应：**
```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "list": [...],
    "total": 100,
    "page": 1,
    "page_size": 10
  }
}
```

**错误响应：**
```json
{
  "code": 400,
  "msg": "错误信息",
  "data": null
}
```

## 十二、静态资源访问

上传的文件通过以下路径访问：

```
/uploads/ai_chat/YYYY/MM/xxx.jpg        # AI问答上传的图片/文档
/uploads/consult/YYYY/MM/xxx.jpg        # 咨询消息中的图片
/uploads/contract/YYYY/MM/yyy.pdf       # 合同文件
/uploads/avatar/YYYY/MM/zzz.jpg         # 用户头像
```

**静态文件路由：**

```python
@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory('uploads', filename)
```

## 十三、案例数据分类

### 案件类型（10种）

1. 合同纠纷
2. 劳动争议
3. 交通事故
4. 婚姻家庭
5. 继承纠纷
6. 侵权纠纷
7. 知识产权纠纷
8. 行政纠纷
9. 医疗纠纷
10. 刑事辩护

### 法律知识分类（10种）

10种分类与案件类型一一对应，每种分类包含3条法律知识，共30条知识数据。

## 十四、数据库迁移脚本

### 14.1 添加file_paths字段

```bash
python migrate_add_file_paths.py
```

该脚本为 `ai_chat_record` 表添加 `file_paths` 字段，用于存储上传文件路径的JSON数组。

### 14.2 添加律师已读字段

```bash
python migrate_add_lawyer_read.py
```

该脚本为咨询消息表添加律师已读状态字段。

## 十五、注意事项

1. **密码安全**：所有密码使用 bcrypt 哈希存储，禁止明文
2. **JWT Token**：默认有效期 24 小时
3. **时区设置**：所有时间字段使用东八区时区
4. **文件上传**：AI问答单文件限制 10MB，其他功能单文件限制 16MB
5. **全文检索**：判例表的 FULLTEXT 索引使用 ngram 分词器
6. **FULLTEXT 自动初始化**：`run.py` 启动时自动检查并创建索引，无需手动操作
7. **两步式相似匹配**：FULLTEXT 粗筛 TOP100 + 内存加权精排，性能大幅提升
8. **四层加权算法**：关键词(20%) + 语义(40%) + 要素(10%) + FULLTEXT(30%)
9. **长文本智能处理**：超过 10 字自动提取法律关键词后查询
10. **降级机制**：FULLTEXT 索引不可用时自动回退到 LIKE 查询
11. **委托状态流转**：pending → accepted → processing → completed/canceled
12. **中文编码**：Flask 配置 `JSON_AS_ASCII=False`，确保中文正常显示
13. **DeepSeek API**：必须配置有效的 API Key 才能使用AI问答功能
14. **RAG配置**：相似度阈值和最大上下文数量可在 `.env` 中调整
15. **文件目录**：确保 `uploads/ai_chat` 目录存在且有写入权限

## 十六、更新日志

### v3.1.0 - 知识库全文检索 + 待办提醒优化

**新增功能：**
- ✅ 法律知识库搜索升级为 MySQL FULLTEXT 全文索引，与判例检索算法保持一致
- ✅ 待审核委托申请添加红点提醒，与未读咨询消息逻辑一致
- ✅ 查看待审核委托后自动标记已读，红点自动消失

**技术优化：**
- 🔧 知识库表 `legal_knowledge` 创建 FULLTEXT 索引（title + content）
- 🔧 律师统计接口 `pending_entrust_count` 改为统计未读委托数量（增加 `is_lawyer_read == False` 条件）
- 🔧 后端启动自动检查并创建知识库表 FULLTEXT 索引

### v3.0.0 - AI智能问答

**新增功能：**
- ✅ AI法律问答模块（SSE流式对话）
- ✅ RAG检索增强（自动引用判例和知识库）
- ✅ 图片和Word文档上传分析
- ✅ 历史会话管理与切换
- ✅ 管理员查看全平台问答记录
- ✅ 合规边界由系统提示词约束（移除关键词黑名单，避免误伤刑事咨询）

**技术实现：**
- 🔧 DeepSeek API集成
- 🔧 SSE Server-Sent Events流式响应
- 🔧 文件上传处理（multipart/form-data）
- 🔧 RAG 检索增强（向量召回 + FULLTEXT 关键词）
- 🔧 AiChatRecord模型新增file_paths字段

**数据库迁移：**
- 新增 `migrate_add_file_paths.py` 迁移脚本

### v2.0.0 - 全文索引重构 + 性能优化

**新增功能：**
- ✅ MySQL FULLTEXT 全文索引 + ngram 中文分词
- ✅ 四层加权相似度算法（关键词20% + 语义40% + 要素10% + FULLTEXT30%）
- ✅ 两步式相似匹配（FULLTEXT 粗筛 TOP100 + 内存加权精排）
- ✅ 长文本智能关键词提取，提升匹配准确性
- ✅ 后端启动自动初始化 FULLTEXT 索引
- ✅ 降级机制，FULLTEXT 不可用时自动回退

**性能优化：**
- 🚀 关键词检索：从 LIKE 全表扫描 → FULLTEXT 索引
- 🚀 相似匹配：从全表遍历 → 两步式策略，大数据量无卡顿
- 🚀 长文本查询：自动提取关键词，解决长文本匹配不准问题

### v1.0.0 - 初始版本

- Flask 后端基础框架
- 三角色权限体系（用户/律师/管理员）
- 律师检索、在线咨询、案件委托
- 判例检索、法律知识库
- 数据统计、个人中心

## 十七、常见问题 FAQ

**Q: AI问答返回空内容或报错？**

A: 请检查：
1. `.env` 文件中的 `LLM_API_KEY` 是否正确配置
2. API Key 是否有效且有余额
3. `LLM_BASE_URL` 是否正确（应为 https://api.deepseek.com/v1）
4. 检查后端日志中的错误信息

**Q: 文件上传失败？**

A: 请检查：
1. 文件格式是否在允许列表中（png/jpg/jpeg/gif/bmp/doc/docx）
2. 文件大小是否超过10MB
3. `uploads/ai_chat` 目录是否存在
4. 目录是否有写入权限

**Q: RAG引用没有返回相关内容？**

A: 可能原因：
1. 数据库中判例/知识库数据不足
2. 相似度阈值设置过高（可调低 `RAG_SIMILARITY_THRESHOLD`）
3. 用户提问与现有内容匹配度不高

**Q: SSE流式响应中断？**

A: 可能原因：
1. 网络连接不稳定
2. DeepSeek API响应超时（可调大 `LLM_TIMEOUT`）
3. 后端服务异常中断

**Q: 管理员查看问答历史时没有显示用户名？**

A: 这是正常现象，如果用户被删除，则无法显示用户名。系统会返回 `user_id` 用于标识。

**Q: 启动后提示 FULLTEXT 索引创建失败？**

A: 请检查 MySQL 是否配置了 `ngram_token_size=2`，并重启 MySQL 服务。

**Q: 如何清空某个用户的AI问答历史？**

A: 用户/律师调用 `/api/ai/chat/clear` 接口可清空自己的历史。管理员如需清空特定用户历史，需直接操作数据库或开发新接口。

---

## 十八、v3.2 工程化改造（可靠性 / 性能 / 可测试性）

这一章记录 2026-12 的一次集中加固：目标不是加功能，而是把「能跑」变成「敢上线、经得起追问」。

### 18.1 修掉两个静默失效的召回通道

| 问题 | 表现 | 根因 | 修复 |
|------|------|------|------|
| 语义召回恒为空 | 没有任何报错，只是 RAG 引用的永远只有关键词结果 | `EMBEDDING_MODEL=deepseek-embed`，而 DeepSeek 无 /embeddings 接口；异常被 `except` 吞掉 | provider 抽象 + `EmbeddingError` 显式抛出 + 离线向量表 |
| 关键词召回恒为空 | `/api/ai/chat` 的 RAG 里关键词层永远 0 分 | `LegalCase.facts.match(q) | LegalCase.judgment.match(q)` 被 SQLAlchemy 拼成两个独立 MATCH，与联合索引 `ft_case_content(facts, judgment)` 不匹配，MySQL 报 **ERROR 1191**（can't find FULLTEXT index matching the column list），同样被吞 | 改手写 `MATCH(facts, judgment) AGAINST(:q)`，失败才降级 LIKE |

**教训：**`except Exception: pass` 是技术债的温床。现在所有降级路径都必须 `logger.warning` 带上异常原文，
并且能通过 `scripts/smoke_api.py` 在真实库上验证「召回是不是真的有内容」。

### 18.2 向量化服务化（`app/services/embedding_service.py`）

```
Provider 抽象
├── LocalHashingProvider  字符 1~3gram 有符号哈希 → TF 向量 → L2 归一化（默认，dim=256，零依赖零成本）
└── OpenAICompatProvider  任意 OpenAI 兼容 /embeddings（bge-m3、text-embedding-3-small…），带重试与维度校验
```

- **O(1) 次 HTTP**：query 只算一次，文档向量离线落库，检索变成 numpy 矩阵点积；
- **增量更新**：`text_hash` 不变则跳过，119 条文档二次构建耗时 ≈ 0（首次 0.29~0.34s）；
- **换模型不脏数据**：`(doc_type, doc_id, model)` 唯一键，维度不符直接报错而不是静默算错；
- **不静默失败**：provider 不可用抛 `EmbeddingError`，调用方决定降级并打日志。

### 18.3 限流从「进程内 dict」升级为可替换实现（`app/utils/rate_limit.py`）

| 实现 | 场景 | 说明 |
|------|------|------|
| `MemoryLimiter` | 单机默认 | deque 滑动窗口 + 线程锁 + 过期键回收 + `max_keys` 上界淘汰 |
| `RedisLimiter` | 多进程/多实例 | ZSET 滑动窗口，配置 `REDIS_URL` 即自动启用 |
| `NoopLimiter` | 压测/本地 | 直通，便于关闭限流 |

- 装饰器返回真实 **HTTP 429** + `Retry-After` + `X-RateLimit-*`，前端可据此退避；
- 登录做**双层限流**：`30 次/5min/IP` + `10 次/5min/(IP:账号)`，兼顾「同一出口 IP 的 NAT 用户」与「撞库单账号爆破」；
- 注册 `5 次/1h/IP`，AI 问答 `10 次/60s`；
- 时钟可注入，所以「窗口过期」「并发计数」「键淘汰」都能被单测确定性覆盖。

**已知限制：** 未配置 Redis 时计数器是进程内的，多 worker 部署下实际额度 = 单 worker 额度 × worker 数。

### 18.4 SSE 输出切块（`app/services/sse.py`）

LLM 按 token 返回，1 个字一帧会把前端重排次数放大数倍。`TextChunker` 按
「标点 / 50 字 / 0.5s」三重条件合并后再下发，兼顾首字延迟与渲染性能；
逻辑从协程里剥离成独立类，边界条件（标点、超长无标点、时间触发、换行分段、flush 残留）全部有单测。

### 18.5 统一响应与 HTTP 状态码

历史约定是「HTTP 200 + body code」。现在 401 / 404 / 405 / 429 / 500 会同时设置**真实状态码**，
body 里的 `code` 保持不变（前端两条拦截分支都能正确处理），便于网关、浏览器与监控识别；
前端 `request.js` 在错误分支优先展示后端 `msg`，429 单独提示。

### 18.6 测试与 CI

```
law-platform-backend/
├── pytest.ini
├── requirements-dev.txt
└── tests/
    ├── conftest.py            # sqlite 内存库 + 种子数据 + 三种角色 token
    ├── test_similarity.py     # 四层加权：权重和校验、边界分值、排序单调
    ├── test_embedding_service.py  # provider 确定性/归一化/打包还原/hash/增量/召回阈值
    ├── test_rate_limit.py     # 假时钟窗口过期、并发计数、max_keys 淘汰、Noop、reset
    ├── test_sse_chunker.py    # 标点/长度/时间/flush/长流不丢字
    ├── test_api_case.py       # 类型、检索降级不 500、相似推荐打分字段
    ├── test_api_auth_rbac.py  # 登录角色校验、RBAC 403、未登录 401、限流 429
    └── test_contract_state.py # 委托状态机：6 条合法迁移 + 7 条非法迁移
```

- 本地：`pytest -q`（59 个用例，约 3s，不依赖 MySQL 与网络）；
- CI：`.github/workflows/ci.yml` 双 job —— 后端 `compileall + pytest`，前端 `npm ci && npm run build`；
- 真实库冒烟：`python scripts/smoke_api.py`（只读，7 项检查，覆盖 FULLTEXT 链路是否真的返回数据）。

### 18.7 已知限制（面试可主动交代）

1. `local` provider 是**词法级**向量（ngram 哈希 + TF），不是真语义模型；对同义改写（“拖欠工资”→“欠薪”）召回弱于 bge-m3 类模型。换成 `openai` provider 只需改 `.env` 并重跑 `build_embeddings.py`。
2. 会话消息仍是**轮询**而非 WebSocket：前端已改为自适应 3s→15s + 后台暂停 + 防并发叠加，但实时性上限仍是秒级；升级路径是 SSE 长连接 + Redis pub/sub。
3. JWT 仍存 localStorage，XSS 面靠「输入转义 + CSP + 短过期 + 401 即清理」兜底；彻底方案是 HttpOnly Cookie + CSRF double-submit，属跨前后端改造，未在本轮落地。
4. 评测集是 49 条判例 + 98 条合成查询的小样本，指标有方差，只能做相对比较，不能当线上效果承诺。
