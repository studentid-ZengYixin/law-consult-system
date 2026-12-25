# 在线法律咨询平台

集法律咨询、律师匹配、案件委托、判例检索、法律知识、AI智能问答于一体的智能化法律服务平台。

## 项目概述

本项目为全栈法律咨询平台，包含：

- **后端服务**（law-platform-backend）：Flask 2.3.3 + MySQL 5.7/8.0
- **前端应用**（law-platform-frontend）：Vue 3.4.x + Element Plus + ECharts

### 核心功能

| 模块 | 功能说明 |
|------|----------|
| AI法律问答 | 智能AI对话、SSE流式响应、RAG检索增强、图片和Word文档上传、历史会话管理、管理员可查看全平台问答记录 |
| 律师服务 | 律师列表检索、详情查看、执业领域/地区筛选、在线咨询入口 |
| 在线咨询 | 用户与律师实时聊天、消息轮询、结束会话、会话列表管理 |
| 案件委托 | 发起委托、接受/拒绝、状态流转、合同上传下载、委托进展提醒 |
| 判例检索 | 关键词全文检索、相似判例智能推荐、10种案件类型分类 |
| 法律知识库 | 法律知识浏览、10种知识分类、搜索筛选、详情弹窗 |
| 数据统计 | 咨询趋势、案件分布、委托状态、收益统计（律师专属） |
| 个人中心 | 个人资料管理、头像上传、账号安全、密码修改 |
| 待办信息 | 律师端显示未读消息/待审核委托(红点提醒)/在办案件/收益统计，用户端显示未读回复/委托进展 |
| 游客首页 | 未登录用户可浏览律师、判例、知识库等公开内容 |

### 技术亮点

- **AI智能问答**：基于DeepSeek大模型的SSE流式对话，支持RAG检索增强（判例+法律知识），支持Word文档正文抽取分析、图片上传（存档查看）
- **MySQL 全文索引 + ngram 中文分词**：实现中文判例和法律知识的全文检索与相似匹配，2 万行影子表实测 P50 比 LIKE 快 **18.1×**
- **四层加权相似度算法**：关键词(20%) + 语义(40%) + 要素(10%) + FULLTEXT(30%)，权重由网格搜索评测确定（NDCG@10 **0.930 → 0.978**），环境变量可覆盖
- **两步式相似匹配**：FULLTEXT 粗筛 TOP100 + 内存加权精排，候选集恒定，不受数据量线性劣化影响
- **chunk 级离线向量化 RAG**：自适应分块（判例 49 篇单块 / 法律知识 70 篇切 164 块）+ 向量落库 + `text_hash` 增量更新，单次问答向量请求由 O(N) 降到 1 次；混合召回 + RRF 融合 + 规则精排，换 bge-m3 后真人问法 MRR 0.471 → **0.827**
- **统一全文召回层**：把搜索栏与 AI 问答各自实现的「手写联合 MATCH + 异常降级」抽成 `retrieval_service`，差异经参数保留（法律术语预处理 / 候选池补齐）；并补 `id` 作为排序 tie-breaker，修复 FULLTEXT 打平时同分项顺序随执行计划漂移导致的召回不可复现与分页跨页重复问题
- **可靠性加固**：滑动窗口限流（内存/Redis 双实现）双层防爆破、XFF 伪造防护、SSE 输出切块、检索降级链路可验证
- **三角色权限体系**：用户 / 律师 / 管理员，各司其职，界面内容差异化展示
- **统一响应格式**：全局异常处理，规范 JSON 结构；401/403/404/405/429/500 同时返回真实 HTTP 状态码
- **JWT 鉴权**：安全的接口访问控制，Token 有效期 24 小时；上传文档（合同/法律文书）需登录鉴权下载，头像等图片资源公开展示
- **工程化**：59 个 pytest 用例 + GitHub Actions CI（后端测试 / 前端构建）+ 真实库冒烟脚本

## AI法律问答功能详解

### 功能概述

AI法律问答模块提供智能化的法律咨询服务，用户、律师、管理员均可使用。

**核心特性：**
- 基于DeepSeek大模型的智能对话
- SSE流式响应，实时展示AI回复内容
- RAG检索增强，自动引用相关判例和法律知识作为参考
- 支持上传图片（png/jpg/jpeg/gif/bmp）和Word文档（doc/docx）
- 历史会话记录保存与管理
- 合规边界由系统提示词约束（仅答法律问题、不提供违法操作指导），不做关键词黑名单误伤
- 管理员可查看全平台用户问答记录

### 文件上传功能

用户在与AI对话时可上传相关文件：Word（.docx）文档正文会被抽取并送入 AI 分析；.doc 旧格式与图片仅作存档查看。

**支持的文件类型：**
| 类型 | 格式 | 单文件大小限制 |
|------|------|----------------|
| 图片 | png, jpg, jpeg, gif, bmp | 10MB |
| Word文档 | doc, docx | 10MB |

**文件存储路径：**
```
uploads/ai_chat/YYYY/MM/xxx.jpg
uploads/ai_chat/YYYY/MM/xxx.docx
```

**文件访问URL：**
```
/uploads/ai_chat/2026/06/xxx.jpg
/uploads/ai_chat/2026/06/xxx.docx
```

### RAG检索增强

AI回复时会自动检索相关判例和法律知识作为参考依据：

- **判例引用**：显示案号、标题、判决要点
- **知识引用**：显示相关法律知识标题
- **来源标识**：清晰标注参考资料的类型和来源

**实现要点：** 离线阶段按自适应策略分块——文档不超过 400 字整篇作为一块，长文档按段落、超长段落再按句切分并保留 50 字重叠；
判例的事实描述多为百字级，因此大多保持单块，避免切碎语义。每块向量化后连同原文写入 `doc_embedding` 表
（唯一键 `(doc_type, doc_id, chunk_index, model)`，`text_hash` 增量更新，换模型自动隔离旧向量）。
在线阶段只算一次 query 向量，与内存矩阵做点积得到语义分，同时用 ngram FULLTEXT 拿关键词分，
两路经 **RRF 倒数排名融合**（只比排名不比原始分数，规避余弦与全文分数不同源的问题）+ **规则特征精排**，取前 7 条注入 prompt。
向量化实现可切换：`local`（ngram 哈希，零成本离线可用）/ `openai` 兼容接口（生产配置 bge-m3）。

**实测**（`scripts/eval_rag.py`，合成集 98 条 + 真人问法 20 条）：
换 bge-m3 后语义路真人问法 MRR 0.296 → **0.785**；整条链路真人问法 Recall@7 **1.000**、MRR **0.827**，
较改造前（0.950 / 0.471）显著提升。权重消融还发现：精排中的词法覆盖率特征在语义模型下由「有益补丁」变为「负收益」，
已按真人问法重新调权。详见 `docs/RAG召回评测.md`。

> 踩过的坑：DeepSeek 官方没有 `/embeddings` 接口，早期配 `deepseek-embed` 会让语义召回
> 静默返回空；联合索引上用两个独立 `MATCH` 会报 MySQL 1191；旧融合按出现顺序去重会丢掉
> 另一路给出的更高分（实测融合后 MRR 0.97 → 0.61）。三者都已修复并补了评测断言。

### 会话管理

- **历史会话列表**：左侧展示历史问答记录
- **会话切换**：点击历史会话可快速加载
- **清空会话**：一键清空所有问答历史
- **管理员权限**：可查看所有用户的问答记录

## 判例检索技术详解

### 全文索引架构

系统基于 **MySQL FULLTEXT 索引 + ngram 中文分词器** 实现高效的法律判例检索。

**索引信息：**
- 索引名称：`ft_case_content` / `idx_legal_case_fulltext`
- 索引字段：`facts`（案情）+ `judgment`（判决正文）
- 分词器：ngram（`ngram_token_size=2`）
- 自动初始化：后端启动时自动检查并创建索引

**两种检索模式：**

| 模式 | 接口 | 算法 | 展示 |
|------|------|------|------|
| 关键词检索 | `/api/case/search` | FULLTEXT MATCH AGAINST | 按相关性排序，无百分比 |
| 相似推荐 | `/api/case/similar` | 全文粗筛 + 四层加权精排 | 相似度百分比 0-100% |

### 四层加权相似度算法

相似推荐采用 **四层加权** 计算相似度，权重来自 `docs/评测报告.md` 的网格搜索，
可用 `WEIGHT_KEYWORD` / `WEIGHT_SEMANTIC` / `WEIGHT_ELEMENT` / `WEIGHT_FULLTEXT` 覆盖：

```
总分 = keyword_score * 0.20 + semantic_score * 0.40 + element_score * 0.10 + fulltext_score * 0.30
```

| 维度 | 权重 | 计算方式 | 说明 |
|------|------|----------|------|
| 关键词匹配 | 20% | 法律关键词交集 / 并集 | 匹配法律专业术语 |
| 语义余弦 | 40% | 向量余弦（本地 ngram / 远程 embedding） | 文本整体语义相似性 |
| 案情要素 | 10% | 当事人/金额/时间等要素匹配 | 案件核心要素匹配 |
| FULLTEXT | 30% | MySQL 全文相关性分数经饱和函数归一化 | 数据库级相关性 |

**评测依据：** 49 条真实判例构造 98 条易/难查询，134 组权重网格搜索：

| 方案 | NDCG@10 | 难样本 NDCG@10 |
|------|---------|----------------|
| 经验基线 0.35/0.35/0.15/0.15 | 0.930 | 0.860 |
| 当前默认 0.20/0.40/0.10/0.30 | 0.978 | 0.957 |

### 两步式相似匹配（性能优化）

为解决全表遍历计算相似度的性能问题，采用两步式策略：

**第一步：粗筛（数据库层）**
- 使用 FULLTEXT 索引快速筛选 TOP 100（`SIMILARITY_ROUGH_TOP_K` 可配）相关案例
- 支持 case_type 案由前置过滤
- 长文本自动提取法律关键词后再查询

**第二步：精排（内存计算）**
- 仅对粗筛后的 100 条数据执行四层加权算法
- 保留每条得分溯源依据（四层分项全部返回给前端）
- 返回 top_n 条最相似结果

**实测（2 万行影子表 / 全表打分对比）：** LIKE 36.34ms → FULLTEXT 2.01ms（P50，18.1×）；
全表打分 2000 行 431ms、8000 行 1730ms（线性劣化），两步式稳定在 292ms。详见 `docs/性能压测报告.md`。

### 长文本智能处理

当输入案情超过 10 字时，自动提取法律关键词进行 FULLTEXT 查询：

- 关键词库：10 大类法律关键词（合同纠纷、劳动争议、交通事故等）
- 提取逻辑：在输入文本中匹配预设法律术语
- 查询构造：取前 10 个匹配关键词，空格分隔后用于 FULLTEXT 查询

## 技术栈

### 后端

- Python 3.9+
- Flask 2.3.3
- Flask-SQLAlchemy 3.1.1
- Flask-JWT-Extended 4.5.3
- Flask-CORS 4.0.0
- PyMySQL 1.1.0
- bcrypt 4.0.1
- Pillow 10.1.0
- MySQL 5.7/8.0（需开启 ngram 分词插件）
- DeepSeek API（AI问答）

### 前端

- Vue 3.4.x（Composition API + `<script setup>`）
- Vite 5.x
- Vue Router 4.x
- Pinia 2.x
- Element Plus 2.4.x
- Axios 1.6.x（全局封装）
- ECharts 5.4.x

## 快速启动

### 环境准备

1. **安装 Python 3.9+**
2. **安装 Node.js 16+**
3. **安装 MySQL 5.7/8.0** 并开启 ngram 分词插件
4. **配置 DeepSeek API Key**（AI问答功能需要）

### 配置 MySQL ngram 分词

在 MySQL 配置文件 `[mysqld]` 节点下添加：

```ini
ngram_token_size=2
```

然后重启 MySQL 服务。

**验证配置：**
```sql
SHOW VARIABLES LIKE 'ngram_token_size';
-- 应返回 2
```

### 配置 DeepSeek API

在后端 `.env` 文件中配置（完整模板见 `law-platform-backend/.env.example`）：

```env
LLM_API_KEY=sk-xxxxxxxxxxxxxxxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
LLM_TIMEOUT=60

# 向量化：local 为本地哈希向量（零依赖开箱可用）；接真实语义模型时用 openai
EMBEDDING_PROVIDER=local
EMBEDDING_DIM=256
RAG_MAX_CONTEXT=7

# 安全：生产环境务必替换为随机值，并通过环境变量注入
SECRET_KEY=随机值
JWT_SECRET_KEY=随机值
# DATABASE_URL=mysql+pymysql://root:123456@127.0.0.1:3306/law_platform?charset=utf8mb4
# TRUST_PROXY_HEADERS=1   # 仅当部署在 Nginx 反代之后才开启
```

> 注意：DeepSeek 官方不提供 `/embeddings` 接口，`EMBEDDING_MODEL` 不要配成
> `deepseek-embed`（早期版本踩过这个坑，语义召回会静默为空）。向量化默认走本地
> `local` provider；要接真实语义模型请用 OpenAI 兼容接口（如 bge-m3）。

### 方法一：一键启动（推荐）

双击 `start.bat` 即可启动前后端服务。

**启动流程：**
1. 启动后端 Flask 服务（端口 5000）
   - 自动检查并创建 FULLTEXT 全文索引
   - 自动连接 MySQL 数据库
2. 等待 3 秒
3. 启动前端 Vue 服务（端口 5173）
   - 自动打开浏览器

**停止服务：**
双击 `stop.bat` 即可关闭所有服务。

### 方法二：VS Code 快捷键启动

1. 打开项目目录
2. 按 `Ctrl + Shift + B`
3. 选择 **"启动系统 (Start)"** 或 **"停止系统 (Stop)"**

### 方法三：手动启动

**启动后端：**
```bash
cd law-platform-backend
pip install -r requirements.txt
python init_db.py   # 初始化数据库（仅首次需要）
python run.py       # 启动后端服务
```

后端服务地址：`http://127.0.0.1:5000`

> 💡 **注意**：`run.py` 启动时会自动检查并创建 FULLTEXT 全文索引，无需手动执行。

**启动前端：**
```bash
cd law-platform-frontend
npm install
npm run dev
```

前端服务地址：`http://localhost:5173`

### 方法四：Docker 一键部署（推荐：无需本地装 Python / Node / MySQL）

项目根目录已配好 `docker-compose.yml`，一条命令拉起「MySQL + 后端 gunicorn + 前端 nginx」整套服务，特别适合简历演示或换电脑后快速复现，不用再手动配 ngram 分词、建库、装依赖。

**前提**：本机已安装 Docker Desktop（含 Docker Compose）。

**最省事：直接双击项目根目录的 `start-docker.bat` 启动、`stop-docker.bat` 停止。** 等价于下面的命令：

```bash
# 在项目根目录执行
docker compose up -d --build
```

首次构建会拉取基础镜像并安装依赖，完成后自动：
1. 启动 MySQL 8.0 容器（已内置 `ngram_token_size=2`，无需手动配）
2. 后端容器启动时自动执行 `init_db.py`（建库、建表、灌测试数据、建 FULLTEXT 索引，幂等可重复跑）
3. 前端构建产物交给 nginx 托管，并反代 `/api` 与 `/uploads` 到后端

**访问地址**：`http://localhost/`（前后端同源，已打通 AI 问答的 SSE 流式输出）

**常用命令：**
```bash
docker compose ps            # 查看容器状态（law-mysql / law-backend / law-frontend）
docker compose logs -f backend   # 看后端日志（含 init_db 结果与接口路由清单）
docker compose down          # 停止并移除容器（数据卷保留，重起数据不丢）
docker compose down -v       # 连同 MySQL 数据卷一起删（重置数据库）
```

**几个说明：**
- 后端 `LLM_API_KEY` 通过 `docker-compose.yml` 的 `env_file` 注入 `law-platform-backend/.env`；`.dockerignore` 已把 `.env` 排除，密钥不会打进镜像。
- 国内构建时后端 pip 走清华镜像、前端 npm 走 npmmirror（已在 Dockerfile 配好）；海外环境可去掉 `-i` 参数。
- 容器内后端用 gunicorn（2 worker、gthread、120s 超时）承载；nginx 对 `/api/ai/` 关闭缓冲、300s 读超时，保证 SSE 流式输出不断。
- 生产建议：`SECRET_KEY` / `JWT_SECRET_KEY` / 数据库密码改用随机强值，别用默认值。

### FULLTEXT 索引说明

系统会在以下时机自动创建 FULLTEXT 索引：
- 执行 `init_db.py` 初始化数据库时
- 启动后端服务 `run.py` 时（自动检查，不存在则创建）
- 索引创建是幂等的，重复执行不会报错

**手动检查索引：**
```sql
SHOW INDEX FROM legal_case WHERE Index_type = 'FULLTEXT';
```

### 测试账号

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

## 项目结构

```
law-consult-system/
├── .venv/                       # Python 虚拟环境
├── .vscode/
│   └── tasks.json              # VS Code 任务配置
├── start.bat                   # 一键启动脚本（本地开发模式）
├── stop.bat                    # 一键停止脚本
├── README.md                   # 项目总览文档
│
├── law-platform-backend/       # 后端服务
│   ├── app/
│   │   ├── __init__.py        # Flask 应用工厂
│   │   ├── config.py          # 配置类
│   │   ├── models/            # 数据模型
│   │   │   ├── user.py        # 用户、律师模型
│   │   │   ├── consult.py     # 咨询会话、消息模型
│   │   │   ├── contract.py    # 案件委托模型
│   │   │   ├── case.py        # 判例、知识库模型
│   │   │   └── ai_chat.py     # AI聊天记录模型
│   │   ├── routes/            # 路由蓝图
│   │   │   ├── auth.py        # 认证路由
│   │   │   ├── lawyer.py      # 律师路由
│   │   │   ├── consult.py     # 咨询路由
│   │   │   ├── contract.py    # 委托路由
│   │   │   ├── case.py        # 案例路由
│   │   │   ├── stats.py       # 统计路由
│   │   │   └── ai_chat.py     # AI问答路由
│   │   ├── services/          # 业务逻辑
│   │   └── utils/             # 工具类
│   │       ├── response.py    # 统一响应封装
│   │       ├── exception.py   # 全局异常处理
│   │       └── auth_decorator.py # 角色权限装饰器
│   ├── uploads/               # 上传文件目录
│   ├── run.py                 # 启动入口（自动初始化 FULLTEXT 索引）
│   ├── init_db.py             # 数据库初始化（建表+测试数据+全文索引）
│   ├── requirements.txt       # 依赖清单
│   ├── add_knowledge_data.py  # 添加知识库数据
│   ├── add_new_legal_cases.py # 添加判例数据
│   ├── migrate_add_file_paths.py # 数据库迁移脚本
│   └── README.md              # 后端详细文档
│
└── law-platform-frontend/      # 前端应用
    ├── src/
    │   ├── api/               # 接口封装
    │   │   └── request.js     # Axios 全局封装
    │   ├── assets/            # 静态资源
    │   │   └── styles/
    │   │       └── global.css # 全局样式和主题色
    │   ├── components/        # 公共组件
    │   │   ├── Layout.vue     # 全局布局组件
    │   │   └── GuestLayout.vue # 游客布局组件
    │   ├── router/            # 路由配置
    │   │   └── index.js       # 路由配置与权限守卫
    │   ├── store/             # 状态管理
    │   │   └── user.js        # 用户状态 Pinia 仓库
    │   └── views/             # 页面组件
    │       ├── Login.vue      # 登录页
    │       ├── Register.vue   # 注册页
    │       ├── GuestHome.vue  # 游客首页（未登录）
    │       ├── Home.vue       # 用户/律师首页
    │       ├── AiChat.vue     # AI法律问答
    │       ├── LawyerList.vue # 律师列表
    │       ├── LawyerDetail.vue # 律师详情
    │       ├── Consult.vue    # 咨询会话（列表 + 聊天）
    │       ├── CaseSearch.vue # 判例检索
    │       ├── CaseSimilar.vue # 案情相似判例匹配
    │       ├── LegalKnowledge.vue # 法律知识库
    │       ├── Contract.vue   # 案件委托与合同管理
    │       ├── EntrustProgress.vue # 委托进展提醒
    │       ├── RunningCaseManage.vue # 在办案件管理
    │       ├── IncomeStatistics.vue # 收益统计（律师）
    │       ├── UserCenter.vue # 个人中心
    │       ├── Stats.vue      # 数据统计（管理员）
    │       └── AdminConsult.vue # 咨询会话管理（管理员）
    ├── package.json
    ├── vite.config.js
    └── README.md              # 前端详细文档
```

## 接口列表

### 认证模块 /api/auth

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/auth/register | POST | 注册 | 匿名 |
| /api/auth/login | POST | 登录 | 匿名 |
| /api/auth/info | GET | 用户信息 | 登录 |
| /api/auth/profile | PUT | 修改信息 | 登录 |
| /api/auth/password | PUT | 修改密码 | 登录 |

### AI问答模块 /api/ai

| 接口 | 方法 | 说明 | 权限 | 备注 |
|------|------|------|------|------|
| /api/ai/stream-chat | POST | SSE流式对话 | 登录 | 支持文件上传、RAG检索增强 |
| /api/ai/chat/history | GET | 问答历史记录 | 登录 | 管理员可查看全平台记录 |
| /api/ai/chat/clear | DELETE | 清空问答历史 | 登录 | 仅清空当前用户历史 |

**流式对话请求参数（JSON格式）：**
```json
{
  "messages": [{"role": "user", "content": "..."}, {"role": "ai", "content": "..."}],
  "new_query": "我的问题内容"
}
```

**流式对话请求参数（文件上传）：**
```
POST /api/ai/stream-chat
Content-Type: multipart/form-data

messages: [{"role": "user", "content": "..."}]
new_query: "请分析这份合同"
files: [图片或Word文档]
```

**流式对话响应格式（SSE）：**
```
data: {"content": "AI回复片段", "status": "streaming"}
data: {"content": "", "status": "completed", "sources": [...], "file_paths": [...]}
```

### 律师模块 /api/lawyer

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/lawyer/list | GET | 律师列表 | 匿名 |
| /api/lawyer/detail/<id> | GET | 律师详情 | 匿名 |
| /api/lawyer/fields | GET | 执业领域 | 匿名 |
| /api/lawyer/update/<id> | PUT | 编辑律师 | 律师/管理员 |
| /api/lawyer/delete/<id> | DELETE | 删除律师 | 管理员 |

### 咨询模块 /api/consult

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/consult/session/create | POST | 创建会话 | 用户 |
| /api/consult/message/send | POST | 发送消息 | 登录 |
| /api/consult/message/list | GET | 消息列表 | 登录 |
| /api/consult/session/list | GET | 会话列表 | 登录 |
| /api/consult/admin/session/list | GET | 全平台会话列表 | 管理员 |
| /api/consult/admin/message/list | GET | 全平台消息列表 | 管理员 |
| /api/consult/session/close/<id> | PUT | 结束会话 | 登录 |

### 委托模块 /api/contract

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/contract/create | POST | 发起委托 | 用户 |
| /api/contract/handle/<id> | PUT | 处理委托 | 律师 |
| /api/contract/status/<id> | PUT | 更新状态 | 律师 |
| /api/contract/cancel/<id> | PUT | 取消委托 | 用户 |
| /api/contract/upload/<id> | POST | 上传合同 | 律师 |
| /api/contract/list | GET | 委托列表 | 登录 |
| /api/contract/detail/<id> | GET | 委托详情 | 登录 |
| /api/contract/mark-progress-read | PUT | 标记委托进展已读 | 用户 |

### 案例模块 /api/case

| 接口 | 方法 | 说明 | 权限 | 备注 |
|------|------|------|------|------|
| /api/case/types | GET | 案件类型 | 匿名 | 返回 10 种案件类型 |
| /api/case/search | GET | 关键词全文检索 | 匿名 | 支持 keyword, case_type, page, page_size |
| /api/case/similar | POST | 相似判例推荐 | 匿名 | 四层加权算法，返回相似度百分比 |
| /api/case/detail/<id> | GET | 判例详情 | 匿名 | |
| /api/case/update | PUT | 编辑判例 | 管理员 | |
| /api/case/delete/<id> | DELETE | 删除判例 | 管理员 | |
| /api/case/knowledge | GET | 知识库列表 | 匿名 | 支持分类筛选和搜索 |
| /api/case/knowledge/detail/<id> | GET | 知识详情 | 匿名 | |
| /api/case/knowledge/add | POST | 添加知识 | 管理员 | |
| /api/case/knowledge/update | PUT | 编辑知识 | 管理员 | |
| /api/case/knowledge/delete/<id> | DELETE | 删除知识 | 管理员 | |

**相似推荐请求参数：**
```json
{
  "content": "案情描述文本",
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

### 统计模块 /api/stats

| 接口 | 方法 | 说明 | 权限 |
|------|------|------|------|
| /api/stats/overview | GET | 咨询概览 | 管理员 |
| /api/stats/case-type | GET | 案件分布 | 管理员 |
| /api/stats/consult-trend | GET | 咨询趋势 | 管理员 |
| /api/stats/lawyer-field | GET | 律师分布 | 管理员 |
| /api/stats/entrust-status | GET | 委托状态 | 管理员 |
| /api/stats/lawyer-home | GET | 律师首页统计 | 律师 |
| /api/stats/lawyer-income | GET | 律师收益统计 | 律师 |
| /api/stats/user-home | GET | 用户首页统计 | 用户 |

## 静态资源

上传的文件通过以下路径访问：

```
/uploads/ai_chat/YYYY/MM/xxx.jpg        # AI问答上传的图片/文档
/uploads/consult/YYYY/MM/xxx.jpg        # 咨询消息中的图片
/uploads/contract/YYYY/MM/yyy.pdf       # 合同文件
/uploads/avatar/YYYY/MM/zzz.jpg         # 用户头像
```

> 访问权限：文档类资源（合同、上传的法律文书、`.doc/.docx/.pdf` 等）需要登录鉴权，
> 前端通过 `downloadUpload()`（带 token 取回 blob 再下载）访问；图片类资源（头像、
> 咨询/AI 配图）为公开展示资源，保持 `<img>` 直连。直接 `window.open`/`<a href>`
> 不带 Authorization 头会被 401 拒绝。

## 统一响应格式

所有接口返回统一 JSON 格式：

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": { ... }
}
```

分页响应：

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

## 案例数据分类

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

### 法律知识分类（10种，与案件类型对应）

10种分类与案件类型一一对应，每种分类包含3条法律知识，共30条知识数据。

## 视觉规范

### 主题色

| 用途 | 色值 |
|------|------|
| 品牌主色 | #165DFF |
| 页面背景 | #f5f7fa |
| 内容卡片 | #ffffff |
| 卡片圆角 | 8px |

### 字体层级

| 层级 | 大小 | 样式 |
|------|------|------|
| 一级标题 | 20px | 加粗 |
| 二级标题 | 16px | 正常 |
| 正文 | 14px | 正常 |
| 辅助说明 | 12px | 灰色 |

## 注意事项

1. **数据库初始化**：首次启动需执行 `python init_db.py` 初始化数据库并插入测试数据
2. **FULLTEXT 索引**：后端启动时自动检查并创建全文索引，无需手动操作；MySQL 必须配置 `ngram_token_size=2`
3. **端口占用**：后端默认 5000，前端默认 5173，确保端口未被占用
4. **跨域**：开发环境前端通过 Vite 代理访问后端，生产环境需配置 CORS
5. **密码与密钥**：测试账号密码均为 123456；`SECRET_KEY` / `JWT_SECRET_KEY` / 数据库凭据 / LLM API Key 等一律通过 `.env` 注入（参考 `law-platform-backend/.env.example`），生产环境必须替换为随机值，切勿提交真实密钥到仓库
6. **时区**：所有时间字段使用东八区时区
7. **文件上传**：AI问答单文件限制 10MB，其他功能单文件限制 16MB
8. **一键启动**：双击 `start.bat` 可快速启动前后端服务，双击 `stop.bat` 停止
9. **VS Code**：按 `Ctrl + Shift + B` 可快速运行启动/停止任务
10. **相似匹配性能**：采用两步式策略（FULLTEXT 粗筛 + 加权精排），大数据量下仍保持流畅
11. **JWT Token**：有效期 24 小时，过期需重新登录
12. **中文编码**：Flask 已配置 `JSON_AS_ASCII=False`，确保中文正常显示
13. **AI问答**：需要配置 DeepSeek API Key，否则无法使用AI对话功能
14. **文件上传路径**：确保后端 `uploads/ai_chat` 目录存在且有写入权限；文档类上传资源需登录鉴权下载（图片类公开）

## 在线文档

- 后端详细文档：[law-platform-backend/README.md](./law-platform-backend/README.md)
- 前端详细文档：[law-platform-frontend/README.md](./law-platform-frontend/README.md)
- 相似度权重评测报告：[docs/评测报告.md](./docs/评测报告.md)
- 检索性能压测报告：[docs/性能压测报告.md](./docs/性能压测报告.md)
- 面试问答（8 个必被追问的点）：[docs/面试问答.md](./docs/面试问答.md)
- 简历项目介绍（含数字出处）：[docs/简历项目介绍.md](./docs/简历项目介绍.md)
- 数据库 ER 图：[docs/系统全局ER图.md](./docs/系统全局ER图.md)

## 更新日志

### v3.5.1 - 清理冗余文件与死代码

- 🧹 删除前端 5 个从未被路由引用的旧版视图（`AdminDashboard.vue` / `ConsultChat.vue` / `ConsultList.vue` / `EntrustList.vue` / `UserProfile.vue`）及空文件 `src/utils/index.js`；同步修正根 README / 前端 README 的项目结构清单
- 🧹 删除根目录遗留的 `.env`（空 Key、无代码读取）与 `uploads/`（后端实际读写 `law-platform-backend/uploads/`）
- 🧹 删除后端模型 `AiChatRecord.to_dict()`（全项目零调用）及各文件中的 13 处未使用 import；清理 `__pycache__` / `.pytest_cache` 缓存目录
- ✅ 清理后 pytest 59 项全过、前端 `vite build` 通过、Docker 镜像重建运行正常，功能零影响

### v3.5.0 - Docker 容器化部署

- 🐳 新增完整 Docker 打包：根目录 `docker-compose.yml`（MySQL 8.0 + 后端 + 前端 nginx），后端/前端各自 `Dockerfile` + `.dockerignore`
- 🐳 后端容器启动自动跑 `init_db.py`（建库建表灌数据建 FULLTEXT 索引），`init_db.py` 数据库连接参数化（读 `DB_HOST/DB_PORT/DB_USER/DB_PASSWORD/DB_NAME`）
- 🐳 新增 `wsgi.py` 生产入口（gunicorn 2 worker / gthread / 120s 超时），nginx 反代 `/api`、`/uploads`，并对 `/api/ai/` 关闭缓冲保 SSE 流式
- 🐳 MySQL 容器内置 `ngram_token_size=2`，前端 nginx 容器做 SPA 路由回退 + 前后端同源
- 🐳 国内构建镜像源：后端 pip 走清华镜像、前端 npm 走 npmmirror（已在 Dockerfile 配好）
- ✅ 本地实测通过：前端页面 200、登录发 token、带 token 访问受保护接口 200、未登录 401

### v3.4.0 - 性能与工程质量优化（N+1 / 配置收编 / 日志）

**性能优化（消灭 N+1 查询）：**
- 🚀 会话列表 / 管理员会话列表 / 今日律师统计三处列表接口，由「循环内逐条查库」改为「批量 IN 查询 + 字典映射 + GROUP BY 一次统计」，单次请求 SQL 数由 O(n) 降到 O(1)

**配置收编：**
- 🔧 LLM 配置（LLM_API_KEY / LLM_BASE_URL / LLM_MODEL / LLM_TIMEOUT）由 ai_chat.py 模块顶层读取，统一收进 `config.py`；SSE 生成器内由调用方传入，避免生成器运行时读配置失效

**日志体系：**
- ✨ 新增集中日志配置（控制台 + 文件轮转 RotatingFileHandler，10MB×5），生产报错可落盘排查；路由清单由 `print` 改为 `logger.info`

**代码整理：**
- 🔧 抽取公共 `app/utils/auth.py::get_current_user_claims()`，ai_chat.py 三接口共用，消除重复的 JWT 解析与命名歧义

### v3.3.0 - 前端工程化收尾（上传地址 / 构建拆包 / .gitignore）

**修复：**
- 🐞 前端上传/下载地址去硬编码：`BASE_UPLOAD_PREFIX` 由写死 `http://127.0.0.1:5000/uploads` 改为相对路径 `/uploads`（开发走 Vite 代理、生产走同源反代），换部署环境不再失效

**新增：**
- ✨ 项目根目录 `.gitignore`（覆盖 `.env` / `.venv` / `node_modules` / `dist` / 上传文件等，防止密钥与依赖误提交）

**优化：**
- 🔧 Vite 构建 `manualChunks` 拆包：业务主包由约 1MB 降至约 15KB，第三方库拆为独立 vendor chunk（利于浏览器长期缓存）
- 🔧 三份 README 权重口径统一为实际值 0.20/0.40/0.10/0.30（清除旧 35%/35%/15%/15% 残留）

### v3.2.0 - 工程化加固（检索可靠性 / 性能口径 / 测试）

**修复（两个静默失效的召回链路）：**
- 🐞 `EMBEDDING_MODEL=deepseek-embed`：DeepSeek 无 `/embeddings` 接口，语义召回长期静默为空
- 🐞 `keyword_search` 用两个独立 `MATCH` 匹配联合索引，MySQL 报 1191，关键词召回同样静默为空
- 🐞 FULLTEXT 降级前未 `rollback`，失败事务导致降级查询抛 `PendingRollbackError`（可降级变 500）

**新增：**
- ✨ 向量化服务 `app/services/embedding_service.py`：provider 抽象（local / openai 兼容）+ `doc_embedding` 缓存表 + 增量更新 + 矩阵缓存
- ✨ `scripts/build_embeddings.py` / `eval_similarity.py` / `bench_search.py` / `smoke_api.py`
- ✨ 滑动窗口限流 `app/utils/rate_limit.py`（内存 / Redis / 直通），登录双层防爆破，返回真实 429 + Retry-After
- ✨ SSE 输出切块器 `app/services/sse.py`（标点 / 长度 / 时间三重合并）
- ✨ 59 个 pytest 用例 + `pytest.ini` + `requirements-dev.txt` + GitHub Actions CI
- ✨ 文档：评测报告、性能压测报告、面试问答、简历项目介绍

**优化：**
- 🔧 四层权重由经验值改为评测确定（0.20/0.40/0.10/0.30），环境变量可覆盖
- 🔧 前端会话轮询改为自适应 3s→15s + 后台暂停 + 防并发叠加
- 🔧 401/404/405/429/500 返回真实 HTTP 状态码，前端优先展示后端 msg

### v3.1.0 - 知识库全文检索 + 待办提醒优化

**新增功能：**
- ✅ 法律知识库搜索升级为 MySQL FULLTEXT 全文索引，与判例检索算法保持一致
- ✅ 待审核委托申请添加红点提醒，与未读咨询消息逻辑一致
- ✅ 查看待审核委托后自动标记已读，红点自动消失

**技术优化：**
- 🔧 知识库表 `legal_knowledge` 创建 FULLTEXT 索引（title + content）
- 🔧 律师统计接口 `pending_entrust_count` 改为统计未读委托数量
- 🔧 前端弹窗打开时自动调用标记已读接口

### v3.0.0 - AI智能问答

**新增功能：**
- ✅ AI法律问答模块（SSE流式对话）
- ✅ RAG检索增强（自动引用判例和知识库）
- ✅ Word文档正文抽取分析 + 图片上传（存档查看）
- ✅ 历史会话管理与切换
- ✅ 管理员查看全平台问答记录
- ✅ 合规边界由系统提示词约束（移除关键词黑名单，避免误伤刑事咨询）

**技术实现：**
- 🔧 DeepSeek API集成
- 🔧 SSE Server-Sent Events流式响应
- 🔧 文件上传处理（multipart/form-data）
- 🔧 RAG 检索增强（向量召回 + FULLTEXT 关键词）

### v2.0.0 - 全文索引重构 + 性能优化

**新增功能：**
- ✅ MySQL FULLTEXT 全文索引 + ngram 中文分词
- ✅ 四层加权相似度算法（关键词20% + 语义40% + 要素10% + FULLTEXT30%）
- ✅ 两步式相似匹配（FULLTEXT 粗筛 TOP100 + 内存加权精排）
- ✅ 长文本智能关键词提取，提升匹配准确性
- ✅ 后端启动自动初始化 FULLTEXT 索引

**性能优化：**
- 🚀 关键词检索：从 LIKE 全表扫描 → FULLTEXT 索引，性能提升数倍
- 🚀 相似匹配：从全表遍历 → 两步式策略，大数据量无卡顿
- 🚀 长文本查询：自动提取关键词，解决长文本匹配不准问题

**修复内容：**
- 🔧 一键启动脚本 start.bat 命令格式修复
- 🔧 stop.bat 增加 Node.js 进程清理
- 🔧 Flask 中文编码问题（JSON_AS_ASCII=False）
- 🔧 FULLTEXT 索引幂等创建，重复执行不报错

### v1.0.0 - 初始版本

- 律师列表检索与详情查看
- 在线实时咨询
- 案件委托与合同管理
- 判例检索与法律知识库
- 数据统计与个人中心
- 三角色权限体系（用户/律师/管理员）

## 常见问题 FAQ

**Q: AI问答功能无法使用？**

A: 请检查：
1. 是否在后端 `.env` 文件中配置了 DeepSeek API Key
2. API Key 是否有效且有余额
3. 后端服务是否正常运行
4. 检查后端日志是否有错误信息

**Q: 上传文件失败？**

A: 请检查：
1. 文件格式是否支持（图片：png/jpg/jpeg/gif/bmp，文档：doc/docx）
2. 文件大小是否超过10MB限制
3. 后端 `uploads/ai_chat` 目录是否存在
4. 检查浏览器控制台是否有错误信息

**Q: 启动后提示 FULLTEXT 索引创建失败怎么办？**

A: 请检查 MySQL 是否配置了 `ngram_token_size=2`，并重启 MySQL 服务。配置后可通过以下 SQL 验证：
```sql
SHOW VARIABLES LIKE 'ngram_token_size';
```

**Q: 相似推荐返回的结果相似度很低？**

A: 这是正常现象。四层加权算法要求严格匹配，只有内容高度相似的案件才会有高分。可以通过增加关键词、选择正确的案件类型来提高匹配精度。

**Q: 为什么有两个 FULLTEXT 索引名称？**

A: `ft_case_content` 是早期版本创建的索引，`idx_legal_case_fulltext` 是 init_db.py 中定义的索引名。两者功能相同，只要存在任一索引即可正常工作。

**Q: 前端页面打不开？**

A: 请检查：
1. 后端服务是否启动（端口 5000）
2. 前端服务是否启动（端口 5173）
3. 浏览器地址是否正确（http://localhost:5173）

**Q: 如何停止所有服务？**

A: 双击 `stop.bat` 即可一键关闭所有服务，包括后端 Flask 和前端 Vite。

**Q: 管理员如何查看其他用户的AI问答记录？**

A: 管理员登录后进入AI法律问答页面，左侧历史会话列表会显示所有用户的问答记录，并标注提问用户的账号。