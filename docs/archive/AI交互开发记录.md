# 法律咨询服务平台 - AI交互开发记录文档

## 项目概述

**项目名称**：法律咨询服务平台（Law Consult System）
**技术栈**：Flask 2.3.3 + Vue 3.4 + MySQL 8.0 + Element Plus + ECharts
**开发方式**：AI辅助全栈开发，通过自然语言交互驱动
**开发周期**：2026年6月24日 - 2026年7月4日

---

## 第一阶段：后端基础架构搭建（2026-06-24）

### 会话1：项目初始化与基础框架

**【用户原始提示词】**：

> 你是一名资深Python后端工程师，请帮我创建一个法律咨询系统后端项目，项目名称为 law-platform-backend。
>
> 技术栈要求：
> - Python 3.9+
> - Flask 2.3.3
> - Flask-SQLAlchemy 3.1.1
> - Flask-JWT-Extended 4.5.3
> - bcrypt 4.0.1
> - MySQL 8.0+（使用PyMySQL驱动）
>
> 项目结构要求：
> 1. 使用Flask应用工厂模式
> 2. 数据库连接URL需追加 ?charset=utf8mb4 防止中文乱码
> 3. 封装统一JSON响应格式（Result工具类）
> 4. 实现全局异常处理器
> 5. 开发JWT角色权限装饰器（支持user/lawyer/admin三种角色校验）
> 6. 配置JWT默认24小时有效期
> 7. 上传目录自动创建逻辑
> 8. 敏感配置信息必须有默认值，支持本地启动
>
> 请创建项目结构、配置文件、工具类和启动文件等，确保所有目录和基础代码完整。

**AI执行内容**：
1. 创建法律咨询系统后端项目结构
2. 实现Flask应用工厂模式create_app()
3. 配置数据库连接，追加?charset=utf8mb4防止中文乱码
4. 封装统一JSON响应格式（Result类）
5. 实现全局异常处理器
6. 开发JWT角色权限装饰器
7. 创建上传目录自动创建逻辑
8. 配置JWT默认24小时有效期

**技术要点**：
- 项目根目录名称为law-platform-backend
- 使用Flask应用工厂模式避免循环导入问题
- 数据库连接URL需追加?charset=utf8mb4确保中文正常存储
- 统一响应格式通过Result工具类实现
- 角色权限装饰器基于JWT claims实现支持三种角色校验

---

### 会话2：数据模型层开发

**【用户原始提示词】**：

> 请帮我创建法律平台后端的数据模型层及数据库初始化脚本，包含以下模型：
>
> 1. **用户模型（User）**：用户名、密码哈希、角色（user/lawyer/admin）、手机号、邮箱、头像、创建时间、更新时间
> 2. **律师详情模型（LawyerProfile）**：与用户一对一关联，真实姓名、执业证号、执业领域、执业年限、律所名称、个人简介、评分、办结案件数
> 3. **咨询会话模型（ConsultSession）**：用户ID、律师ID、会话状态（ongoing/closed）、最后消息、最后消息时间
> 4. **咨询消息模型（ConsultMessage）**：会话ID、发送方类型（user/lawyer）、发送方ID、消息内容、图片URL、是否已读
> 5. **案件委托模型（CaseEntrust）**：委托人ID、律师ID、委托标题、案件描述、状态（pending/accepted/processing/completed/canceled）、合同文件路径、委托金额
> 6. **法律判例模型（LegalCase）**：案号、案件标题、案件类型、审理法院、判决日期、案情事实、判决结果、法律依据（facts和judgment字段创建FULLTEXT联合索引，使用ngram分词器）
> 7. **法律知识库模型（LegalKnowledge）**：知识标题、分类、知识内容
>
> 技术规范：
> - 所有表使用InnoDB引擎、utf8mb4字符集
> - 密码使用bcrypt哈希存储
> - 外键设置 ondelete='CASCADE'
> - 时间字段使用datetime类型并自动更新
> - 使用SQLAlchemy Enum类型定义角色和状态字段
> - 初始化脚本需具备幂等性
>
> 请创建app/models/目录下的所有模型文件和init_db.py数据库初始化脚本。

**AI执行内容**：
1. 创建app/models/__init__.py模型统一导出入口
2. 创建app/models/user.py用户和律师详情模型
3. 创建app/models/consult.py咨询会话和消息模型
4. 创建app/models/contract.py案件委托模型
5. 创建app/models/case.py法律判例和知识库模型
6. 创建init_db.py数据库初始化脚本

**核心数据模型**：

| 表名 | 说明 | 核心字段 |
|------|------|---------|
| sys_user | 用户表 | id, username, password_hash, role, phone, email, avatar |
| lawyer_profile | 律师详情表 | id, user_id, real_name, license_number, practice_field, practice_years, firm_name, rating |
| consult_session | 咨询会话表 | id, user_id, lawyer_id, status, last_message, last_msg_time |
| consult_message | 咨询消息表 | id, session_id, sender_type, sender_id, content, image_url, is_read |
| case_entrust | 案件委托表 | id, user_id, lawyer_id, title, description, status, contract_file, amount |
| legal_case | 法律判例表 | id, case_number, title, case_type, court, facts, judgment, legal_basis |
| legal_knowledge | 法律知识库表 | id, title, category, content |

**技术要点**：
- 所有表使用InnoDB引擎、utf8mb4字符集
- 密码使用bcrypt哈希存储
- 外键设置ondelete='CASCADE'
- LegalCase表对facts和judgment字段创建带ngram分词器的联合FULLTEXT索引
- 初始化脚本具备幂等性

---

### 会话3：认证模块开发

**【用户原始提示词】**：

> 请帮我开发认证模块，包括用户注册、登录、获取当前用户信息、修改个人信息和修改密码五个接口。
>
> 接口要求：
> 1. **用户注册 POST /api/auth/register**
>    - 支持三种角色注册：user、lawyer、admin
>    - 律师注册需同时创建sys_user和lawyer_profile记录
>    - 用户名唯一性校验
>    - 密码使用bcrypt哈希存储
>
> 2. **用户登录 POST /api/auth/login**
>    - 校验用户名和密码
>    - 生成JWT Token，包含user_id、username、role
>    - JWT有效期24小时
>
> 3. **获取当前用户信息 GET /api/auth/info**
>    - 需JWT认证
>    - 返回用户信息（剔除password_hash字段）
>    - 律师角色需关联返回lawyer_profile信息
>
> 4. **修改个人信息 PUT /api/auth/update**
>    - 需JWT认证
>    - 支持修改手机号、邮箱、头像
>    - 律师角色可修改个人简介等执业信息
>
> 5. **修改密码 PUT /api/auth/password**
>    - 需JWT认证
>    - 校验旧密码
>    - 新密码使用bcrypt哈希存储
>
> 请新建app/routes/auth.py认证路由文件，并修改app/__init__.py注册auth蓝图。

**AI执行内容**：
1. 新建app/routes/auth.py认证路由文件
2. 修改app/__init__.py注册auth蓝图
3. 实现五个认证相关接口：
   - POST /api/auth/register - 用户注册
   - POST /api/auth/login - 用户登录
   - GET /api/auth/info - 获取当前用户信息
   - PUT /api/auth/update - 修改个人信息
   - PUT /api/auth/password - 修改密码

**技术要点**：
- 律师注册需同时创建sys_user和lawyer_profile记录
- JWT生成需包含user_id、username、role
- 密码使用bcrypt哈希存储
- 需对用户名进行唯一性校验
- 获取用户信息接口需剔除password_hash字段

---

### 会话4：律师模块开发

**【用户原始提示词】**：

> 请帮我开发律师模块相关接口，包括律师列表分页查询、律师详情查询、执业领域列表和律师信息编辑更新。
>
> 接口要求：
> 1. **律师列表分页查询 GET /api/lawyer/list**
>    - 匿名可访问（无需登录）
>    - 分页参数：page（默认1）、page_size（默认10，最大100）
>    - 筛选参数：practice_field（执业领域精准筛选）、region（地区精准筛选）
>    - 关键词搜索：keyword模糊匹配real_name、firm_name、introduction、practice_field四个字段
>    - 排序参数：sort（rating评分降序/practice_years执业年限降序，默认rating）
>    - 需JOIN关联User表与LawyerProfile表查询
>    - introduction截取前100字作为摘要
>
> 2. **律师详情查询 GET /api/lawyer/detail/<int:lawyer_id>**
>    - 匿名可访问
>    - 关联查询LawyerProfile和User表
>    - 合并用户基础信息与律师详情
>
> 3. **执业领域列表 GET /api/lawyer/fields**
>    - 匿名可访问
>    - 查询所有非空的practice_field字段值，去重排序返回
>
> 4. **律师信息编辑更新 PUT /api/lawyer/update/<int:lawyer_id>**
>    - 需JWT认证
>    - 权限校验：管理员可修改所有，律师仅能修改本人信息，普通用户无权限
>    - 支持修改：real_name、license_number、practice_field、practice_years、firm_name、introduction
>    - 评分、办结案件数仅管理员可修改
>
> 请新建app/routes/lawyer.py路由文件，并修改app/__init__.py注册lawyer蓝图。

**AI执行内容**：
1. 新建app/routes/lawyer.py路由文件
2. 修改app/__init__.py注册lawyer蓝图
3. 实现四个接口：
   - GET /api/lawyer/list - 律师列表分页查询
   - GET /api/lawyer/detail/<id> - 律师详情查询
   - GET /api/lawyer/fields - 执业领域列表
   - PUT /api/lawyer/update/<id> - 律师信息编辑更新

**技术要点**：
- 律师列表需JOIN关联User表与LawyerProfile表查询
- 分页参数需校验page最小1、page_size最大100
- 关键词搜索需匹配real_name、firm_name、introduction、practice_field四个字段
- 编辑接口需双重权限校验：管理员可编辑所有，律师仅能编辑本人

---

### 会话5：咨询模块开发

**【用户原始提示词】**：

> 请帮我完成咨询模块的开发，需要实现以下5个核心接口：
>
> 1. **创建咨询会话 POST /api/consult/session/create**
>    - 需JWT认证，仅user和admin角色可发起咨询
>    - 入参：lawyer_id（目标律师ID）
>    - 会话自动去重：同一用户与同一律师只能有一个进行中会话（status='ongoing'）
>    - 若存在进行中会话则复用，否则创建新会话
>
> 2. **发送咨询消息 POST /api/consult/message/send**
>    - 需JWT认证，仅会话双方（user_id或lawyer_id）可发送
>    - 支持文本和图片（multipart/form-data）
>    - 图片上传：格式校验（jpg/jpeg/png/gif）、大小限制（5MB）、UUID命名、按年月分目录存储
>    - 根据当前用户角色自动判定sender_type（user/lawyer）
>    - 更新会话表的last_message和last_msg_time字段
>
> 3. **获取消息列表 GET /api/consult/message/list**
>    - 需JWT认证
>    - 入参：session_id、page、page_size
>    - 权限校验：必须是会话成员
>    - 自动标记已读：批量更新对方发送的未读消息为已读
>
> 4. **获取会话列表 GET /api/consult/session/list**
>    - 需JWT认证
>    - 根据当前用户ID筛选参与的会话
>    - 返回每个会话的未读消息数量
>
> 5. **结束咨询会话 PUT /api/consult/session/close/<int:session_id>**
>    - 需JWT认证，仅会话成员可结束
>    - 状态校验：已closed状态直接返回成功（幂等设计）
>    - 更新会话状态为closed
>
> 请新建app/routes/consult.py路由文件，并修改app/__init__.py注册consult蓝图，创建uploads/consult目录。

**AI执行内容**：
1. 新建咨询路由文件app/routes/consult.py
2. 修改app/__init__.py注册consult蓝图并创建uploads/consult目录
3. 实现5个核心接口：
   - POST /api/consult/session/create - 创建咨询会话
   - POST /api/consult/message/send - 发送咨询消息
   - GET /api/consult/message/list - 获取消息列表
   - GET /api/consult/session/list - 获取会话列表
   - PUT /api/consult/session/close/<id> - 结束咨询会话

**技术要点**：
- 会话自动去重：同一用户与同一律师只能有一个进行中会话
- 身份自动判定：根据当前用户角色确定sender_type
- 图片上传安全：格式校验、大小限制（5MB）、UUID重命名、按月分目录
- 消息已读自动标记：获取消息列表时批量更新对方未读消息
- 接口权限区分：用户可创建会话、双方均可发送消息、登录用户查看自己的会话

---

### 会话6：案件委托模块开发

**【用户原始提示词】**：

> 请帮我开发案件委托模块，包括7个接口及相关文件创建与修改，需遵循技术栈、权限、状态流转等规则。
>
> 接口要求：
> 1. **发起案件委托 POST /api/contract/create**
>    - 需JWT认证，仅user角色可发起
>    - 入参：lawyer_id、title、description、amount
>    - 创建委托记录，初始状态为pending
>
> 2. **处理委托申请 PUT /api/contract/handle/<int:entrust_id>**
>    - 需JWT认证，律师/管理员可操作
>    - 律师接受（accepted）或拒绝（canceled）
>    - 状态校验：仅pending状态可处理
>
> 3. **更新委托状态 PUT /api/contract/status/<int:entrust_id>**
>    - 需JWT认证，律师/管理员可操作
>    - 状态流转校验函数validate_status_transition
>    - 合法流转：pending→accepted→processing→completed，任意非终止状态→canceled
>
> 4. **取消委托申请 PUT /api/contract/cancel/<int:entrust_id>**
>    - 需JWT认证
>    - 用户可取消自己的pending委托
>    - 律师/管理员可取消任意非终止状态委托
>
> 5. **上传合同文件 POST /api/contract/upload/<int:entrust_id>**
>    - 需JWT认证，律师/管理员可上传
>    - 文件格式校验：pdf/doc/docx
>    - 文件大小校验：最大10MB
>    - UUID重命名，按年月分目录存储
>
> 6. **查看委托列表 GET /api/contract/list**
>    - 需JWT认证
>    - 按角色筛选数据范围：用户看"我的发起"，律师看"我的受托"，管理员查看全部
>    - 支持状态筛选、分页
>
> 7. **查看委托详情 GET /api/contract/detail/<int:entrust_id>**
>    - 需JWT认证
>    - 权限校验：必须是委托相关方
>
> 请新建app/routes/contract.py路由文件，修改app/__init__.py注册contract蓝图，创建uploads/contract目录。

**AI执行内容**：
1. 新建app/routes/contract.py路由文件
2. 修改app/__init__.py注册contract蓝图
3. 创建uploads/contract目录
4. 实现7个案件委托相关接口：
   - POST /api/contract/create - 发起案件委托
   - PUT /api/contract/handle/<id> - 处理委托申请
   - PUT /api/contract/status/<id> - 更新委托状态
   - PUT /api/contract/cancel/<id> - 取消委托申请
   - POST /api/contract/upload/<id> - 上传合同文件
   - GET /api/contract/list - 查看委托列表
   - GET /api/contract/detail/<id> - 查看委托详情

**状态流转规则**：
```
pending → accepted → processing → completed
    ↓          ↓            ↓
  canceled   canceled    canceled
```

**技术要点**：
- 状态流转需严格遵循pending→accepted→processing→completed/canceled
- 不同角色有不同操作权限
- 合同文件上传需校验格式（pdf/doc/docx）、大小（10MB）并UUID重命名
- 取消委托仅限pending状态
- 列表查询需按角色筛选数据范围

---

### 会话7：案例检索模块开发

**【用户原始提示词】**：

> 请帮我开发法律平台后端的案例检索模块，包含案件类型列表、关键词全文检索、相似判例推荐、判例详情查询和法律知识库检索五个接口。
>
> 接口要求：
> 1. **获取案件类型列表 GET /api/case/types**
>    - 匿名可访问
>    - 查询所有非空case_type字段值，去重排序返回
>
> 2. **关键词全文检索 GET /api/case/search**
>    - 匿名可访问
>    - 入参：keyword、case_type、page、page_size
>    - 使用MySQL FULLTEXT索引（MATCH AGAINST IN BOOLEAN MODE）
>    - 适配ngram中文分词
>    - 案件类型筛选与全文检索条件为AND关系
>    - 关键词为空时退化为按判决日期倒序的普通分页查询
>    - 按相关性分数和日期排序
>
> 3. **相似判例推荐 POST /api/case/similar**
>    - 匿名可访问
>    - 入参：content（案情描述）、case_type、top_n
>    - 三层加权相似度算法：
>      - 法律实体关键词匹配（0-40分）
>      - 语义余弦相似度（0-40分）
>      - 案情要素匹配（0-20分）
>    - 返回相似度评分和各维度分数
>
> 4. **判例详情查询 GET /api/case/detail/<int:case_id>**
>    - 匿名可访问
>    - 返回完整判例信息（含facts、judgment、legal_basis）
>
> 5. **法律知识库检索 GET /api/case/knowledge**
>    - 匿名可访问
>    - 入参：keyword、category、page、page_size
>    - 支持关键词全文检索和分类筛选
>
> 请新建app/routes/case.py路由文件，并修改app/__init__.py注册case蓝图。

**AI执行内容**：
1. 新建app/routes/case.py路由文件
2. 修改app/__init__.py注册case蓝图
3. 实现五个案例检索相关接口：
   - GET /api/case/types - 案件类型列表
   - GET /api/case/search - 关键词全文检索
   - POST /api/case/similar - 相似判例推荐
   - GET /api/case/detail/<id> - 判例详情查询
   - GET /api/case/knowledge - 法律知识库检索

**核心算法**：
- 全文检索：使用MATCH(facts, judgment) AGAINST(:keyword IN BOOLEAN MODE)
- BOOLEAN模式适配ngram中文分词效果最佳
- 案件类型筛选与全文检索条件为AND关系
- 关键词为空时退化为按判决日期倒序的普通分页查询

---

### 会话8：数据统计模块开发

**【用户原始提示词】**：

> 请帮我开发数据统计模块，包含5个管理员权限接口，要求符合技术栈规范、权限控制、性能优化和ECharts数据格式要求。
>
> 接口要求：
> 1. **咨询数据概览 GET /api/stats/overview**
>    - 仅管理员可访问（@role_required('admin')）
>    - 返回：咨询会话总数量、今日新增咨询会话数、消息总条数
>
> 2. **案件类型分布统计 GET /api/stats/case-type**
>    - 仅管理员可访问
>    - 按case_type分组统计数量，降序排列
>    - 返回数据适配ECharts饼图：[{ "name": "合同纠纷", "value": 45 }, ...]
>
> 3. **咨询趋势统计 GET /api/stats/consult-trend**
>    - 仅管理员可访问
>    - 返回近30天每日新增咨询会话量
>    - 使用DATE_FORMAT按东八区日期分组
>    - 补零：确保每一天都有数据
>    - 适配ECharts折线图：{ "xAxis": [...], "series": [...] }
>
> 4. **律师执业领域分布统计 GET /api/stats/lawyer-field**
>    - 仅管理员可访问
>    - 按practice_field分组统计律师人数，降序排列
>    - 适配ECharts柱状图：{ "xAxis": [...], "series": [...] }
>
> 5. **委托状态分布统计 GET /api/stats/entrust-status**
>    - 仅管理员可访问
>    - 按status分组统计委托数量
>    - 中文映射（pending→待确认等）
>    - 按固定顺序排列，适配ECharts环形图
>
> 请新建app/routes/stats.py路由文件，并修改app/__init__.py注册stats蓝图。

**AI执行内容**：
1. 新建app/routes/stats.py路由文件
2. 修改app/__init__.py注册stats蓝图
3. 修复app/utils/auth_decorator.py兼容性问题
4. 实现5个统计接口：
   - GET /api/stats/overview - 咨询数据概览
   - GET /api/stats/case-type - 案件类型分布
   - GET /api/stats/consult-trend - 近30天咨询趋势
   - GET /api/stats/lawyer-field - 律师执业领域分布
   - GET /api/stats/entrust-status - 委托状态分布

**技术要点**：
- 所有接口需使用@role_required('admin')装饰器
- 统计需使用SQL原生GROUP BY聚合查询
- 近30天趋势数据需补零保证日期连续
- 返回格式需直接兼容ECharts渲染

---

## 第二阶段：前端基础页面开发（2026-06-24）

### 会话9：前端项目初始化与律师页面开发

**【用户原始提示词】**：

> 请帮我开发律师列表页和详情页，包括路由配置、筛选功能、卡片展示、分页、详情信息展示及操作按钮等功能，并遵循指定的技术栈、视觉规范和代码规范。
>
> 核心技术栈：
> - Vue 3.4.x（Composition API + `<script setup>`）
> - Vite 5.x
> - Vue Router 4.x
> - Pinia 2.x
> - Element Plus 2.4.x
> - Axios 1.6.x
>
> 全局视觉规范：
> - 主色调 #165DFF（品牌蓝）
> - 禁用橙色
> - 卡片圆角 8px
> - 字体层级规范
>
> 律师列表页（LawyerList.vue）要求：
> 1. 筛选栏：执业领域下拉框、关键词搜索框（300ms防抖）、排序方式
> 2. 律师卡片：头像、姓名、执业领域、律所、执业年限、评分、简介摘要
> 3. 响应式网格布局
> 4. 骨架屏加载状态
> 5. 空状态提示
> 6. 分页功能
>
> 律师详情页（LawyerDetail.vue）要求：
> 1. 律师信息完整展示
> 2. 咨询和委托操作按钮（未登录拦截）
> 3. ID校验
> 4. 蓝色主题标签
>
> 请修改src/router/index.js配置路由：/lawyers对应列表页，/lawyer/:id对应详情页，所有登录角色可访问。

**AI执行内容**：
1. 完成LawyerList.vue开发（列表页）
2. 完成LawyerDetail.vue开发（详情页）
3. 修改router/index.js配置路由

**列表页功能**：
- 执业领域筛选
- 关键词搜索（300ms防抖）
- 排序（评分/执业年限）
- 响应式网格布局
- 骨架屏、空状态
- 分页功能

**详情页功能**：
- 律师信息完整展示
- 咨询和委托操作按钮
- 未登录拦截
- 蓝色主题标签

---

### 会话10：在线咨询页面开发

**【用户原始提示词】**：

> 请帮我开发在线咨询页面，包括会话列表和聊天窗口，实现消息发送、轮询刷新、会话切换等核心功能，并符合指定的技术栈和视觉规范。
>
> 关键规则：
> 1. 轮询生命周期：组件挂载时启动3秒轮询，unmount时清除定时器
> 2. 消息方向判断：当前用户发送的蓝色右对齐，对方消息白色左对齐
> 3. 消息发送格式：文本和图片使用multipart/form-data
> 4. 自动滚动：新消息时自动滚动到底部
> 5. 会话切换：点击左侧会话项切换右侧聊天窗口
> 6. 未读红点：会话列表显示未读消息数量
> 7. 空状态：无会话/无消息时显示空状态提示
> 8. 图片上传校验：格式（jpg/png/gif）、大小（5MB）
> 9. 输入行为：Enter发送，Shift+Enter换行
> 10. 路由配置：/consult，meta.roles=['user','lawyer']
>
> 页面布局：
> - 左侧300px固定宽度会话列表
> - 右侧自适应宽度聊天窗口
>
> 会话列表展示：头像、昵称、最后消息、时间戳、未读红点
> 聊天窗口：消息气泡、消息发送区（文本框+图片上传+发送按钮）
>
> 请新建src/views/Consult.vue文件，并修改src/router/index.js文件。

**AI执行内容**：
1. 新建Consult.vue文件
2. 修改router/index.js文件
3. 实现左右分栏布局（300px会话列表 + 自适应聊天窗口）

**核心功能**：
- 会话列表：头像、昵称、最后消息、时间、未读红点
- 聊天窗口：消息气泡（当前用户蓝色右对齐/对方白色左对齐）
- 消息发送：文本/图片/混合
- 轮询机制：3秒间隔，unmount时清除定时器
- 会话切换、结束会话
- 空状态处理
- Enter发送/Shift+Enter换行

---

### 会话11：案例检索页面开发

**【用户原始提示词】**：

> 请帮我开发法律判例智能检索页面，包含关键词检索和相似判例匹配功能，需遵循指定技术栈、视觉规范和业务逻辑。
>
> 页面路由：/case-search，匿名可访问
> 接口参数严格对应：
> - 关键词检索接口参数：keyword、case_type、page、page_size
> - 相似推荐接口参数：content、case_type、top_n
>
> 搜索防抖：关键词输入300ms后再触发查询，回车/点击搜索按钮立即触发
> 筛选条件变化必须重置页码：案件类型切换、重新搜索时page自动重置为1
>
> 页面模块：
> 1. 顶部通栏搜索区：大标题「法律判例智能检索」、大尺寸搜索框、热门案由标签
> 2. 筛选工具栏：案件类型下拉框、结果统计
> 3. 结果列表区：每条判例卡片含标题、相似度标签、案号、案情摘要等
> 4. 相似判例匹配侧边面板：悬浮按钮触发，多行文本输入，匹配结果展示
> 5. 判例详情弹窗：分区块展示案情事实、判决结果、法律依据
>
> 相似度得分需用蓝色渐变突出展示，长文本需截断处理并提供展开查看功能。
>
> 请完成CaseSearch.vue页面开发，并更新router/index.js路由配置。

**AI执行内容**：
1. 完成CaseSearch.vue页面开发
2. 更新router/index.js路由配置

**页面模块**：
- 顶部搜索区：大标题、大尺寸搜索框、热门案由标签
- 筛选工具栏：案件类型下拉框、结果统计
- 结果列表区：判例卡片（标题、相似度标签、案号、案情摘要）
- 相似判例匹配侧边面板：悬浮按钮触发，多行文本输入，匹配结果展示
- 判例详情弹窗：分区块展示案情事实、判决结果、法律依据

---

### 会话12：案件委托页面开发

**【用户原始提示词】**：

> 请帮我开发案件委托与合同管理主页面，包含列表展示、筛选、详情查看、创建委托等功能，并确保符合技术栈、视觉规范和业务规则要求。
>
> 路由配置：path:'/contract'，meta设置roles:['user','lawyer','admin']
> 状态标签配色符合蓝白体系规范
>
> 角色视角区分逻辑：
> - 用户查"我的发起"
> - 律师查"我的受托"
> - 管理员可切换查看全部
>
> 页面功能：
> 1. 顶部筛选栏：状态标签筛选（与后端参数同步）
> 2. 委托卡片列表：骨架屏、空状态
> 3. 动态操作按钮（根据状态显示不同按钮）
> 4. 委托详情弹窗
> 5. 创建委托表单
> 6. 合同上传下载：支持PDF/DOC/DOCX格式，限制10MB
> 7. 状态流转：pending→accepted→processing→completed/canceled
> 8. 分页功能
>
> 跳转逻辑：从律师详情页发起委托时预填律师信息。
>
> 请新建src/views/Contract.vue，更新src/router/index.js，更新src/components/Layout.vue。

**AI执行内容**：
1. 新建src/views/Contract.vue
2. 更新src/router/index.js
3. 更新src/components/Layout.vue

**核心功能**：
- 状态标签筛选（与后端参数同步）
- 角色视角区分（用户查"我的发起"、律师查"我的受托"、管理员可切换）
- 动态操作按钮（根据状态显示不同按钮）
- 委托详情弹窗
- 创建委托表单
- 合同上传下载（PDF/DOC/DOCX，10MB限制）
- 状态流转
- 分页功能

---

### 会话13：数据统计页面开发

**【用户原始提示词】**：

> 请帮我开发数据统计分析页面，包含权限控制、核心指标卡片和四个图表，遵循指定技术栈和视觉规范。
>
> 技术栈：Vue 3.4、Vite 5、ECharts 5.4
> 视觉规范：蓝色 #165DFF 主题、8px 圆角卡片
> 权限规则：路由meta和页面内双重校验（仅admin角色可访问）
> ECharts生命周期管理：resize/dispose 防止内存泄漏
>
> 页面布局：
> 1. 标题区
> 2. 4个核心指标卡片（咨询总数、今日新增、案件总数、律师总数）
> 3. 2x2图表网格：
>    - 近30天趋势折线图
>    - 案件类型饼图
>    - 律师领域柱状图
>    - 委托状态环形图
>
> 请新建src/views/Stats.vue数据统计主页面，更新router/index.js配置路由权限，修改Layout.vue控制菜单显隐。

**AI执行内容**：
1. 新建Stats.vue数据统计主页面
2. 更新router/index.js配置路由权限
3. 修改Layout.vue控制菜单显隐

**页面布局**：
- 标题区
- 4个核心指标卡片（咨询总数、今日新增、案件总数、律师总数）
- 2x2图表网格：
  - 近30天趋势折线图
  - 案件类型饼图
  - 律师领域柱状图
  - 委托状态环形图

**技术要点**：
- 路由meta和页面内双重校验实现权限控制
- ECharts需处理resize和dispose防止内存泄漏
- 并行请求优化数据加载性能
- 蓝色系渐变配色符合专业数据分析视觉风格

---

### 会话14：个人中心页面开发

**【用户原始提示词】**：

> 请帮我开发个人中心页面，包含个人资料、账号安全等功能，实现角色差异化展示、全局状态同步、头像上传、修改密码等功能，并配置相关路由和导航入口。
>
> 路由配置：/profile，meta.roles=['user', 'lawyer', 'admin']
> 全局状态同步：Pinia的updateUserInfo方法同步更新用户信息到全局状态和localStorage
>
> 页面结构：
> 1. 左侧220px固定宽度功能菜单（个人信息、账号安全、我的咨询、我的委托、退出登录）
> 2. 右侧自适应内容区
>
> 角色差异化显示：
> - 普通用户：仅显示基本信息
> - 律师：额外可编辑执业信息字段
> - 管理员：不能修改律师执业字段
>
> 头像上传：支持jpg/png格式，2MB限制，UUID重命名
> 密码修改：前端校验，成功后自动退出登录
> 跳转闭环：所有跳转逻辑完整闭环
>
> 请新建UserCenter.vue个人中心主页面，更新router/index.js配置路由/profile，更新store/user.js添加updateUserInfo方法，更新Layout.vue设置个人中心入口跳转。

**AI执行内容**：
1. 新建UserCenter.vue个人中心主页面
2. 更新router/index.js配置路由/profile
3. 更新store/user.js添加updateUserInfo方法
4. 更新Layout.vue设置个人中心入口跳转

**页面结构**：
- 左侧220px固定宽度功能菜单（个人信息、账号安全、我的咨询、我的委托、退出登录）
- 右侧自适应内容区

**角色差异化**：
- 普通用户：仅显示基本信息
- 律师：额外可编辑执业信息字段
- 管理员：不能修改律师执业字段

---

## 第三阶段：Bug修复与功能完善（2026-06-24）

### 会话15：后端404问题修复

**【用户原始提示词】**：

> 我启动后端服务后，访问所有URL都返回404，包括根路径、业务接口和静态资源。请帮我排查并修复这个问题，然后生成三份项目文档：后端README、前端README、项目总览README。

**根因分析**：蓝图注册缺少url_prefix参数

**修复内容**：
1. 修复蓝图注册，添加正确的url_prefix
2. 生成三份项目文档（后端README、前端README、项目总览README）

**验证结果**：根路径、业务接口和静态资源可正常访问，启动时打印所有已注册路由清单

---

### 会话16：路由权限弹窗问题修复

**【用户原始提示词】**：

> 前端页面全屏重复弹出「无权限访问该页面」提示，包括两种场景：未登录拦截跳转失效和登录后角色匹配校验错误。请帮我修复路由守卫权限校验逻辑异常问题。

**根因分析**：
1. 未登录拦截跳转失效
2. 登录后角色匹配校验错误
3. 路由守卫缺少节流控制

**修复内容**：
1. 重写路由守卫权限校验逻辑
2. 修复用户状态仓库逻辑（state从localStorage初始化）
3. 配置路由meta权限
4. 修复Layout侧边栏菜单角色显隐逻辑

**路由守卫流程**：
```
公开路由(meta.public:true) → 直接放行
无token → 跳转/login（携带redirect参数）
有token无userRole → 调用/api/auth/info获取信息
角色不匹配 → 跳转/403（单次弹窗，3秒节流）
```

---

### 会话17：测试用例与缺陷修复

**【用户原始提示词】**：

> 请为在线法律咨询前后端分离平台生成完整标准化测试用例、执行自动化测试并修复发现的代码缺陷。需要覆盖7个模块（登录/权限、律师列表/详情、咨询聊天、案件委托、法律案例检索、管理员统计、个人中心），包含24个测试用例，并执行11个核心接口的自动化测试。

**工作内容**：
1. 创建TEST_CASES.md文档（7个模块，24个测试用例）
2. 执行后端API自动化测试（11个核心接口）
3. 修复app/routes/case.py中的高优先级缺陷

**发现的Bug**：
- case.py中keyword分支params缺少limit/offset参数导致500错误

---

### 会话18：咨询页面图片404弹窗修复

**【用户原始提示词】**：

> 咨询页面重复弹出「请求的资源不存在」提示，特别是切换会话时持续出现。请帮我解决这个问题。

**问题描述**：咨询页面重复弹出「请求的资源不存在」提示

**根因分析**：无效/空图片路径触发404请求，消息渲染时生成img标签导致错误

**修复方案（三层拦截）**：
1. 工具函数层：getFullUploadImg()过滤空/无效路径，返回完整URL
2. 模板层：v-if条件判断，仅对有效URL渲染img标签
3. 错误事件层：错误节流，同类错误3秒内只提示一次

**额外优化**：
- 切换会话时清除错误定时器
- 已结束会话不再轮询拉取消息

---

## 第四阶段：游客浏览功能改造（2026-06-24）

### 会话19：游客首页与布局开发

**【用户原始提示词】**：

> 请帮我完成游客浏览功能改造，实现游客与登录用户的双向跳转闭环。具体要求：
>
> 1. 新增游客资讯首页（GuestHome.vue）：顶部导航栏、主视觉横幅、全局快速检索框、四大功能卡片、底部页脚
> 2. 新增游客布局组件（GuestLayout.vue）：仅包含顶部导航栏和插槽，导航栏左侧Logo、中间导航菜单、右侧登录/注册按钮
> 3. 重构登录页面（Login.vue）：三角色选择（普通用户、执业律师、平台管理员）、登录/注册Tab切换
> 4. 重构路由配置（router/index.js）：根路径重定向至/guest-home，分类公开路由和登录受限路由，重写路由守卫
> 5. 适配后端接口：登录/注册接口支持role参数
>
> UI严格匹配蓝白统一主题 #165DFF，使用 `<script setup>` 组合式API，样式scoped隔离，复用项目已有的Element Plus组件。

**AI执行内容**：
1. 新增src/views/GuestHome.vue（游客资讯首页）
2. 新增src/components/GuestLayout.vue（游客页面通用顶部导航布局）
3. 重构src/views/Login.vue（三角色选择+登录注册Tab切换）
4. 重构src/router/index.js（路由分类+布局自动匹配+守卫重写）
5. 适配后端接口（登录/注册支持role参数）

**游客首页内容**：
- 顶部导航栏（Logo、导航菜单、登录/注册按钮）
- 蓝色通栏主视觉横幅
- 全局快速检索框
- 四大功能卡片行
- 底部页脚

**登录页面改造**：
- 三角色单选（普通用户、执业律师、平台管理员）
- 登录/注册Tab切换
- 律师注册额外填写执业信息字段

---

### 会话20：登录注册页面分离

**【用户原始提示词】**：

> 点击注册按钮一直跳转到登录页面，而不是独立的注册页面。请帮我实现登录和注册页面的分离，创建独立的Register.vue注册页面。

**问题描述**：点击注册按钮跳转到登录页而不是独立注册页

**修复内容**：
1. 创建独立的Register.vue注册页面
2. 从Login.vue移除注册Tab
3. 在router/index.js添加/register路由
4. 更新GuestLayout.vue注册按钮跳转至/register
5. 两页互加跳转链接

---

### 会话21：律师数据完善

**【用户原始提示词】**：

> 请帮我更新律师列表页律师资料数据，替换空白/无效条目为完整真实的律师档案。要求6位律师卡片，包含：姓名、专业领域（劳动纠纷、家庭法、刑事辩护等）、律所、执业年限（3-18年）、评分（4.2-4.9）、80-120字专业简介。保持张明信息不变，格式与张明一致。

**AI执行内容**：
1. 在init_db.py中创建/更新5个律师账号
2. 每位律师包含：姓名、专业领域、律所、执业年限、评分、简介
3. 保留张明信息不变
4. 共6位律师卡片，各有不同专业领域

---

### 会话22：双重导航与空白问题修复

**【用户原始提示词】**：

> 登录后页面存在双重导航和内容空白问题：登录后/home页面主体空白，登录状态访问/lawyer/list、/case-search等公开路由时错误渲染游客导航且内容空白。请帮我修复路由布局嵌套和路由守卫逻辑错误。

**问题描述**：
1. 登录后/home页面主体空白
2. 登录状态访问公开路由时错误渲染游客导航且内容空白

**根因分析**：路由布局嵌套和路由守卫逻辑错误

**修复内容**：
1. 重构router/index.js路由布局匹配逻辑
2. 重写路由守卫beforeEach逻辑
3. 修复Home.vue、LawyerList.vue、CaseSearch.vue页面空白问题
4. 修改App.vue统一控制布局（根据登录状态动态切换）

---

### 会话23：更多律师数据与领域扩展

**【用户原始提示词】**：

> 请帮我新增两个法律执业领域：交通事故纠纷和企业法律顾问，每个领域5位新律师。前端LawyerList.vue追加10位律师数据，筛选下拉框新增两个领域，后端init_db.py插入10个律师账号（用户名使用姓名拼音小写，初始密码123456）。

**AI执行内容**：
1. 前端LawyerList.vue追加10位律师数据
2. 筛选下拉框新增两个领域
3. 后端init_db.py插入10个律师账号
4. 用户名使用姓名拼音小写，初始密码123456

**最终领域数量**：8个（合同纠纷、劳动争议、交通事故、婚姻家庭、刑事辩护、知识产权、房产纠纷、企业法律顾问）

---

## 第五阶段：业务功能深化（2026-06-25）

### 会话24：律师首页统计模块改造

**【用户原始提示词】**：

> 请帮我将律师首页的系统概览卡片替换为轻量化律师业务统计模块。移除原来的三张卡片（咨询会话数、消息数、注册律师数），替换为三张新的业务卡片：未读咨询消息（带红点通知）、待审核委托申请、在办案件总数。后端新增 GET /api/stats/lawyer-home 接口返回律师专属数据。卡片样式与现有卡片保持一致（8px圆角、白色背景、#165DFF主题色），支持hover效果和点击跳转至/consult和/contract页面。

**AI执行内容**：
1. 移除原三张系统概览卡片
2. 新增三张业务卡片：
   - 未读咨询消息（带红点通知）
   - 待审核委托申请
   - 在办案件总数
3. 后端新增GET /api/stats/lawyer-home接口
4. 卡片点击跳转至/consult和/contract页面

---

### 会话25：律师收益统计功能

**【用户原始提示词】**：

> 请帮我开发律师首页第四张快捷卡片「收益统计」，要求与现有三张卡片视觉完全一致，完成四栏布局。卡片使用白色背景、8px圆角、阴影、蓝色线条货币图标、hover效果，标题「收益统计」，副标题「查看已办结案件累计收入」。新增 /income-statistics 路由（meta: { roles: ['lawyer'] }）指向 IncomeStatistics.vue 页面。后端开发 GET /api/stats/lawyer-income 接口返回累计/本月/本年收益、分月明细和已办结案件详情。收益统计页面包含标题栏+时间筛选、三张统计卡片、月度收益柱状图（ECharts）、已办结案件收益明细列表。

**AI执行内容**：
1. 前端Home.vue添加第四张卡片
2. 新增/income-statistics路由及IncomeStatistics.vue页面
3. 后端新增GET /api/stats/lawyer-income接口

**收益统计页面**：
- 标题栏+时间筛选
- 三张统计卡片（累计/本月/本年）
- 月度收益柱状图（ECharts）
- 已办结案件收益明细列表

**数据来源**：实时从case_entrust表计算，无冗余存储

---

### 会话26：委托进展通知功能

**【用户原始提示词】**：

> 请帮我为普通用户首页增加第二张统计卡片「案件委托新进展提醒」，与原有的「未读回复消息」卡片共同完成三栏弹性布局（第三栏预留空白注释）。
>
> 功能要求：
> 1. 普通用户首页待办信息区域采用三栏弹性布局，目前已实现两栏（未读回复消息、案件委托新进展提醒），第三栏预留空白注释
> 2. 待办卡片UI规范：纯白底色、8px圆角、统一阴影、内边距；左侧图标（未读回复为浅蓝对话气泡，委托进展为浅绿文件夹）；中间大号加粗数字+下方浅灰小字标题；hover时轻微上浮加深阴影
> 3. 待办卡片红点显示规则：未读数量>0时显示红色数字角标
> 4. 未读回复消息统计逻辑：仅统计当前用户名下咨询会话中，律师回复但用户未查看的消息总数
> 5. 案件委托新进展统计逻辑：仅统计当前用户名下，律师操作后用户尚未查看状态的委托单据（非pending状态且is_progress_read=false）
> 6. 普通用户首页待办卡片文字必须使用"未读回复消息"，而非"未读咨询消息"以符合用户身份
> 7. 待办卡片跳转路由必须正确：未读回复消息卡片跳转到/my-consult，案件委托新进展提醒卡片跳转到/entrust-progress
> 8. 案件委托新进展提醒卡片点击必须跳转至专门的进展通知页面（/entrust-progress），而非通用委托管理页面
> 9. 委托进展查看后必须自动标记已读：进入进展通知页面时调用标记接口，首页统计仅显示未读进展
> 10. 委托状态变更时必须重置已读状态：律师执行接受/拒绝/开始办理/标记完成操作时，is_progress_read字段自动设为false
>
> 后端开发要求：
> - case_entrust表新增is_progress_read字段（默认true，律师操作后变为false）
> - 修改/api/stats/user-home接口仅统计未读进展
> - 新增标记已读接口：进入进展通知页面时调用，将当前用户名下所有未读委托标记为已读
> - 修改委托状态变更相关接口，状态变更时自动将is_progress_read设为false
>
> 前端开发要求：
> - Home.vue添加新卡片（浅绿文件夹图标+红色数字角标）
> - 新建EntrustProgress.vue进展通知页面，展示委托进展列表
> - 进入页面时调用标记接口
> - 跳转逻辑：未读回复消息卡片跳转/my-consult，案件委托新进展提醒卡片跳转/entrust-progress

**AI执行内容**：
1. 前端Home.vue添加新卡片（浅绿文件夹图标+红色数字角标）
2. 新建EntrustProgress.vue进展通知页面
3. 后端case_entrust表新增is_progress_read字段
4. 修改/api/stats/user-home接口仅统计未读进展
5. 查看进展页面时自动标记全部为已读
6. 修改委托状态变更接口，状态变更时自动将is_progress_read设为false
7. 路由配置/entrust-progress

---

## 第六阶段：系统优化与扩展（2026-06-26）

### 会话27：会话权限修复

**【用户原始提示词】**：

> 我发现所有角色都能查看他人的会话信息，这不符合权限要求。请帮我修复咨询模块的会话权限问题。
>
> 会话访问权限规则：
> 1. 所有角色只能查看自己参与的会话
>    - user角色：只能看到user_id=自己的会话
>    - lawyer角色：只能看到lawyer_id=自己的会话
>    - admin角色：只能看到user_id=自己 OR lawyer_id=自己的会话
> 2. 会话操作权限规则：只有会话双方（user_id和lawyer_id对应账号）才能发送消息和结束会话
>
> 请修改后端consult.py中的会话列表、消息列表、发送消息接口权限逻辑，并修复在线沟通按钮的跳转逻辑（应先创建会话再跳转至咨询页面）。

**根因分析**：管理员权限范围过大，普通用户/律师权限控制不完善

**修复内容**：
1. 后端consult.py修改会话列表、消息列表、发送消息接口权限逻辑
2. 统一规则：所有角色只能查看自己参与的会话
   - user角色：只能看到user_id=自己的会话
   - lawyer角色：只能看到lawyer_id=自己的会话
   - admin角色：只能看到user_id=自己 OR lawyer_id=自己的会话
3. 修复在线沟通按钮跳转逻辑（先创建会话再跳转）

---

### 会话28：相似匹配算法优化

**【用户原始提示词】**：

> 我在测试相似判例推荐功能时，发现输入完全相同的案情事实进行匹配时，相似度只能达到91%，无法达到100%。而且多次搜索相同内容时结果会有差异。请帮我分析原因并修复这个问题，让相同案情能够获得100%的相似度。

**根因分析**：
1. 判例侧比对文本包含案情+判决结果，用户输入仅包含案情，导致文本不对称
2. FULLTEXT数据库相关性分数（0-15分）基于语料库统计权重，受数据量和词频影响，无法达到满分，理论最高分仅85+<15分

**修复内容**：
1. 修改case.py中calculate_law_similarity函数的比对范围，仅对比案情事实（facts字段）
2. 修改算法：在文本完全相同时强制FULLTEXT层满分，以实现100%相似度
3. 验证：相同案情可获得100%相似度

---

### 会话29：咨询页角色标签功能

**【用户原始提示词】**：

> 请帮我在咨询会话列表和聊天窗口中，头像旁添加彩色角色标签区分用户/律师/管理员角色。
>
> 身份标签UI规范：
> 1. 三色区分用户/律师/管理员角色，全站统一圆角小标签（圆角4px、小号浅色文字、紧凑内边距）
> 2. 用户user：浅灰底色 #e5e7eb，深灰文字，标签文字「用户」
> 3. 律师lawyer：主题浅蓝底色 #dbeafe，蓝色#165DFF文字，标签文字「律师」
> 4. 管理员admin：浅橙底色 #fee2e2，红色#f56c6c文字，标签文字「管理员」
> 5. 仅展示对话对方身份，当前登录用户自身不展示
>
> 后端要求：在consult.py的会话列表和详情接口返回数据中添加other_user.role字段
> 前端要求：在Consult.vue的左侧会话侧边栏和右侧聊天窗口头部都添加角色标签

**AI执行内容**：
1. 后端consult.py的会话列表和详情接口添加other_user.role字段
2. 前端Consult.vue添加角色标签：
   - 左侧会话侧边栏
   - 右侧聊天窗口头部
3. 配色方案：
   - 用户：浅灰#e5e7eb + 深灰文字
   - 律师：浅蓝#dbeafe + 蓝色#165DFF文字
   - 管理员：浅橙#fee2e2 + 红色#f56c6c文字
4. 仅展示对话对方身份，当前登录用户自身不展示

---

### 会话30：游客首页功能扩展

**【用户原始提示词】**：

> 请帮我在guest-home页面左侧添加三个功能栏，并实现跳转联动：
> 1. 当前位置：显示用户当前所在地区
> 2. 热门城市律师：列出北京、上海、广州、深圳、天津、杭州、南京、南昌等热门城市，点击跳转至律师列表页并自动筛选该地区律师
> 3. 热门法律知识：列出几个热门法律知识关键词，点击跳转至法律知识库页并自动搜索
>
> 后端要求：
> - 律师模型（LawyerProfile）新增region字段
> - 为40位律师按地区循环分配（北京→上海→广州→深圳→天津→杭州→南京→南昌）
> - 各地区需有对应的律所名称，确保律师地区与律所名称匹配
> - 律师列表接口GET /api/lawyer/list支持region参数精准筛选
>
> 前端要求：
> - GuestHome.vue左侧添加三列功能区
> - LawyerList.vue支持URL参数（如?region=北京）自动搜索对应地区律师
> - LegalKnowledge.vue支持URL参数（如?keyword=xxx）自动搜索对应知识
> - 跳转联动：点击热门城市/热门法律知识时跳转至对应页面并自动执行搜索

**AI执行内容**：
1. GuestHome.vue左侧添加三列功能区
2. 律师模型新增region字段，40位律师分配地区数据
3. LawyerList.vue支持URL参数自动搜索地区律师
4. LegalKnowledge.vue支持URL参数自动搜索知识
5. 后端律师列表接口支持region参数筛选
6. 各地区匹配对应律所名称

---

### 会话31：案件类型扩展

**【用户原始提示词】**：

> 请帮我将判例检索页面的案件类型扩展至十种，缺少相应类型案例时添加适量数据。
>
> 案件类型要求：从原有5种扩展至10种，新增以下5种类型：
> 1. 继承纠纷
> 2. 侵权纠纷
> 3. 知识产权纠纷
> 4. 行政纠纷
> 5. 医疗纠纷
>
> 数据要求：
> - 每种新增类型至少添加4条真实判例数据，共20条
> - 判例数据需包含：案号、案件标题、案件类型、审理法院、判决日期、案情事实、判决结果、法律依据
> - 通过脚本add_new_legal_cases.py添加数据，脚本需支持重复运行（重复运行不重复插入）
>
> 前端要求：
> - CaseSearch.vue快捷标签区域覆盖全部10种案件类型
> - 筛选下拉框同步更新

**AI执行内容**：
1. 从5种扩展到10种（新增继承纠纷、侵权纠纷、知识产权纠纷、行政纠纷、医疗纠纷）
2. 每种新增类型添加4条判例数据，共20条
3. 前端CaseSearch.vue快捷标签覆盖全部10种
4. 通过add_new_legal_cases.py脚本添加数据（支持重复运行）

---

## 第七阶段：AI法律问答模块开发（2026-06-27 ~ 2026-06-28）

### 会话32：AI问答基础模块

**【用户原始提示词】**：

> 请帮我为Flask+Vue法律咨询系统开发一个完整的AI法律问答流式对话模块，要求与现有业务代码完全隔离，不影响原有功能。
>
> 接口前缀：所有AI接口统一前缀/api/ai/，与原有业务接口区分
> 接口规范：所有接口返回项目统一标准JSON格式，错误码与现有系统对齐
> 日志要求：AI接口请求、AI第三方调用、异常信息全部写入后台日志
> 代码隔离：不修改case.py、lawyer.py、consult.py、contract.py、knowledge.py原有任何代码
>
> 访问权限：
> - 已登录user、lawyer、admin均可正常进入AI问答页面、发起提问
> - 未登录游客拦截
>
> 历史记录查看权限（后端数据库过滤为主，前端展示为辅）：
> - admin管理员可查看平台全量用户AI问答记录
> - lawyer律师仅展示本人账号产生的对话
> - user普通用户仅查看自身账号提问产生的对话
>
> 删除权限：清空会话仅能删除当前登录账号自身对话，管理员无批量删除他人对话权限
> 接口安全：后端对所有AI接口做角色数据过滤，前端仅做展示限制，防止越权查询
>
> LLM密钥安全：
> - LLM密钥存放于后端目录.env文件，非项目根目录.env
> - 前端抓包无法获取密钥，杜绝盗刷风险
>
> 限流控制：单用户高频提问触发限流（每分钟≤10次），返回友好文字提示，不会持续调用第三方AI接口
> 敏感内容检测：后端拦截违法敏感提问（政治、色情、暴力、邪教等），不转发至大模型
> 数据持久化：
> - 执行init_db脚本自动生成ai_chat_record数据表，重复执行无报错
> - 问答成对持久存入数据库，刷新页面历史对话不丢失
> - 多轮提问上下文连贯
>
> 异常处理：AI接口超时、余额不足、网络异常均捕获，向前端推送友好错误提示，后端服务不崩溃
>
> 后端开发要求：
> 1. 新建app/routes/ai_chat.py
> 2. 三个核心接口：
>    - POST /api/ai/stream-chat - SSE流式对话核心
>    - GET /api/ai/chat/history - 分页查询历史记录
>    - DELETE /api/ai/chat/clear - 清空对话
> 3. 在app/models/__init__.py添加AiChatRecord模型（含id、user_id、role、content、file_paths、create_time字段）
> 4. 修改init_db.py自动生成ai_chat_record表
> 5. requirements.txt添加requests和python-dotenv依赖
>
> 前端开发要求：
> 1. 新建src/views/AiChat.vue页面
> 2. 添加/ai-chat路由和导航菜单
> 3. 页面布局：顶部标题栏 + 左侧历史会话列表 + 右侧聊天区 + 底部输入区
> 4. UI风格与现有系统统一（#165DFF蓝色主题、8px圆角卡片、一致hover效果）

**AI执行内容（后端）**：
1. 新建app/routes/ai_chat.py
2. 三个核心接口：
   - POST /api/ai/stream-chat - SSE流式对话核心
   - GET /api/ai/chat/history - 分页查询历史记录
   - DELETE /api/ai/chat/clear - 清空对话
3. 在app/models/__init__.py添加AiChatRecord模型
4. 修改init_db.py自动生成ai_chat_record表
5. requirements.txt添加requests和python-dotenv依赖

**AI执行内容（前端）**：
1. 新建src/views/AiChat.vue页面
2. 添加/ai-chat路由和导航菜单
3. 页面布局：顶部标题栏 + 左侧历史会话列表 + 右侧聊天区 + 底部输入区

**安全机制**：
- LLM密钥存放于后端.env文件，前端无法获取
- 单用户限流（每分钟10次）
- 敏感内容检测（政治、色情、暴力、邪教等）
- 角色数据隔离（admin看全部，用户看自己）

---

### 会话33：AI输出质量优化

**【用户原始提示词】**：

> AI法律问答模块的回答存在以下问题：句子不完整、逻辑断层、响应碎片化。请帮我修复这些问题，确保AI输出连贯、结构化、格式良好。

**问题描述**：AI回答句子不完整、逻辑断层、碎片化

**修复内容（后端）**：
1. 重写System Prompt，强制结构化输出（法条引用+结论+步骤+风险提示）
2. LLM参数调整：temperature=0.3, max_tokens=1024, top_p=0.6（降低随机性，防止截断）
3. SSE流式输出优化：片段缓存、断句检测、过滤空/乱码片段

**修复内容（前端）**：
1. 文本缓冲，按完整词/句渲染
2. 去除重复标点、清理不完整换行

---

### 会话34：RAG检索增强功能

**【用户原始提示词】**：

> 请帮我为现有AI问答模块开发RAG检索增强功能，自动关联系统本地的法律知识库和案例数据库，让AI回答能引用平台自己的法律资料，避免幻觉。
>
> 开发前提：
> - 基于已完成的AI问答基础模块（ai_chat.py、AiChatRecord模型、AiChat.vue页面、DeepSeek流式SSE接口）
> - 完整保留原有对话代码、接口和页面功能
>
> RAG检索增强算法（两步召回）：
> 1. 语义向量召回：调用DeepSeek接口get_text_embedding(text)生成向量，计算与库中判例/知识的余弦相似度，取相似度≥0.6的Top4
> 2. 关键词召回：使用MySQL FULLTEXT索引检索Top3
> 3. 合并去重，最多取Top7作为参考上下文
>
> 后端开发要求：
> 1. 在POST /api/ai/stream-chat接口中新增RAG检索逻辑
> 2. 实现get_text_embedding(text)函数调用DeepSeek接口生成向量
> 3. 实现semantic_search(语义向量召回)和keyword_search(关键词召回)函数
> 4. 实现build_rag_context(构建参考上下文)函数
> 5. System Prompt追加RAG规则（基于资料回答、末尾列引用来源）
>
> 前端开发要求：
> 1. AiChat.vue中AI回答下方添加来源引用展示模块
> 2. 区分判例（蓝色标签）和法律知识（绿色标签）
> 3. 显示案号、标题等元数据

**AI执行内容（后端）**：
1. 在/stream-chat接口中新增RAG检索逻辑
2. get_text_embedding(text)调用DeepSeek接口生成向量
3. 混合检索策略：
   - 语义向量召回Top4（余弦相似度≥0.6）
   - 关键词召回Top3（MySQL FULLTEXT）
   - 合并去重，取Top7作为参考上下文
4. System Prompt追加RAG规则（基于资料回答、末尾列引用来源）

**AI执行内容（前端）**：
1. AiChat.vue中AI回答下方添加来源引用展示模块
2. 区分判例（蓝色标签）和法律知识（绿色标签）
3. 显示案号、标题等元数据

---

### 会话35：AI文件上传功能

**【用户原始提示词】**：

> 请帮我实现AI法律问答模块的文件上传功能，要求所有身份（用户、律师、管理员）在与AI进行法律问答时均可上传图片和Word文档。
>
> 文件上传功能要求：
> - 支持图片格式：jpg/jpeg/png/gif
> - 支持Word文档格式：doc/docx
> - 文件大小限制：最大10MB
> - 文件存储路径：uploads/ai_chat/年/月/UUID文件名
>
> 后端开发要求：
> 1. stream-chat接口支持multipart/form-data格式
> 2. 新增文件保存函数：格式校验+大小校验（10MB）
> 3. AiChat模型新增file_paths JSON数组字段，存储文件路径列表
>
> 前端开发要求：
> 1. AiChat.vue添加多文件上传按钮
> 2. 预览区：图片显示缩略图，Word文档显示文档图标，支持删除功能
> 3. 消息展示支持图片预览和文档下载链接
> 4. vite.config.js添加/uploads代理配置

**AI执行内容（后端）**：
1. stream-chat接口支持multipart/form-data格式
2. 文件保存函数：格式校验+大小校验（10MB）
3. 存储路径：uploads/ai_chat/年/月/文件名
4. AiChat模型新增file_paths JSON数组字段

**AI执行内容（前端）**：
1. AiChat.vue添加多文件上传按钮
2. 预览区（缩略图/文档图标+删除功能）
3. 消息展示支持图片预览和文档下载链接
4. vite.config.js添加/uploads代理配置

---

### 会话36：管理员咨询管理功能

**【用户原始提示词】**：

> 管理员账号存在两个问题需要修复：
> 1. 查看user1账号的AI对话时只能看到用户消息，缺失AI回复
> 2. 管理员需要专属的AI聊天窗口
>
> 此外，用户和律师与AI的聊天记录需持久化保存，支持下次登录查看。
>
> 管理员功能要求：
> - 管理员身份登录时，导航栏上方需新增「咨询会话管理」功能入口，点击后跳转至专属页面查看所有用户和律师的聊天记录
> - 管理员需有专属的AI聊天窗口
>
> 聊天记录保存要求：用户和律师与AI的聊天记录均需持久化保存，支持下次登录查看
>
> 后端修复要求：
> 1. 修复AI回复保存逻辑，确保AI回复能正确存入数据库
> 2. 新增管理员专属接口：
>    - GET /api/consult/admin/session/list - 查看全平台咨询会话列表
>    - GET /api/consult/admin/message/list - 查看任意会话的消息详情
>
> 前端开发要求：
> 1. 新建AdminConsult.vue管理员咨询会话管理页面
> 2. 左侧：所有用户与律师的咨询会话列表（头像、姓名、角色标签、最后消息预览）
> 3. 右侧：选中会话完整消息（用户蓝色气泡、律师白色气泡，标注角色标签）
> 4. 导航栏新增「咨询会话管理」菜单，仅管理员可见，点击跳转至该页面

**AI执行内容（后端）**：
1. 修复AI回复保存逻辑（@response.call_on_close + 新Flask app context）
2. 新增管理员专属接口：
   - GET /api/consult/admin/session/list - 全平台会话列表
   - GET /api/consult/admin/message/list - 任意会话消息详情

**AI执行内容（前端）**：
1. 新建AdminConsult.vue管理员咨询会话管理页面
2. 左侧：所有用户与律师的咨询会话列表（头像、姓名、角色标签、最后消息）
3. 右侧：选中会话完整消息（用户蓝色气泡、律师白色气泡+角色标签）
4. 导航栏新增「咨询会话管理」菜单（仅管理员可见）

---

## 第八阶段：检索性能优化（2026-06-27 ~ 2026-06-29）

### 会话37：全文索引重构与相似匹配性能优化

**【用户原始提示词】**：

> 请帮我检查项目中判例检索功能是否已实现基于全文检索，并对法律判例检索功能进行最小改动、收益最大的优化，重点包括全文索引重构和相似匹配性能优化。
>
> 优化要求：
> 1. 全文索引重构：init_db.py添加FULLTEXT索引自动创建逻辑（使用ngram解析器支持中文分词）
> 2. 关键词检索接口重构：改用MATCH AGAINST IN BOOLEAN MODE，按相关性分数+日期排序，返回ft_score字段
> 3. 相似判例接口改进（两步式架构）：
>    - 阶段1：FULLTEXT检索粗筛TOP100
>    - 阶段2：对这100条执行四层加权算法精排
> 4. 四层加权算法权重调整（新增FULLTEXT得分权重）：
>    - 法律实体关键词匹配 35%
>    - 语义余弦相似度 35%
>    - 案情要素匹配 15%
>    - FULLTEXT得分 15%

**AI执行内容**：
1. init_db.py添加FULLTEXT索引自动创建逻辑（ngram解析器）
2. 重构关键词检索接口：改用MATCH AGAINST IN BOOLEAN MODE，按相关性分数+日期排序，返回ft_score字段
3. 改进相似判例接口（两步式）：
   - 阶段1：FULLTEXT检索粗筛TOP100
   - 阶段2：对这100条执行三层加权算法
4. 新增FULLTEXT得分权重15%，总权重：
   - 关键词35% + 语义35% + 要素15% + FULLTEXT 15%

---

### 会话38：错字容错搜索优化

**【用户原始提示词】**：

> 我在搜索判例时输入了错字关键词（如"孤子女共同分割"），结果无法搜索出任何案例。请帮我实现相同词语和相似语义的搜索并标红相同部分，让搜索功能能容错错字输入。

**问题描述**：搜索关键词输入错字时无法搜索出结果

**修复内容（后端）**：
1. case.py搜索逻辑改用FULLTEXT NATURAL LANGUAGE MODE
2. 关键词按2字拆分搜索（如"孤子女共同分割"→"孤子 子女 女共 共同 同分 分割"）
3. FULLTEXT结果不足5条时补充LIKE模糊匹配（2字以上连续片段OR连接）
4. 结果去重合并按相关性排序

**修复内容（前端）**：
1. CaseSearch.vue改进highlightKeyword函数
2. 智能标红：完整匹配优先、片段匹配（2字以上）、从长到短标红、单字兜底
3. 加强XSS防护

---

### 会话39：法律知识库搜索同步优化

**【用户原始提示词】**：

> 请帮我把法律知识库的搜索功能与案例检索保持一致，实现相同的关键词标红效果。让法律知识库搜索也支持输入少量错字或不同字但包含相同片段的记录，并能智能标红匹配的关键词片段。

**AI执行内容**：
1. 后端case.py采用完整匹配+分片匹配组合策略
2. 前端LegalKnowledge.vue新增highlightKeyword智能标红函数
3. v-html在标题和摘要中显示高亮效果

---

## 第九阶段：用例图与实验报告（2026-06-29 ~ 2026-07-04）

### 会话40：系统总体用例图

**【用户原始提示词】**：

> 请扫描项目，帮我绘制一个符合标准的系统总体用例图，结构清晰合理美观好看。
>
> 用例图布局要求：竖向布局（top to bottom direction），角色在左侧纵向排列（游客→用户→律师→管理员），系统边界内模块从上到下排列（认证→律师服务→法律检索→咨询会话→案件委托→AI问答→数据统计）
>
> 角色颜色标识要求：游客浅灰色底色#E5E7EB，用户/律师主题浅蓝底色#DBEAFE，管理员浅橙底色#FEE2E2
>
> 泛化关系定义：用户继承游客权限（User --|> Guest）
>
> 扩展关系定义：上传合同文件extend发起案件委托，上传文件extend发起AI问答

**AI执行内容**：
1. 生成Mermaid格式用例图（40个用例，7大模块）
2. 生成PlantUML格式用例图（竖向布局）
3. 包含4种角色（游客、用户、律师、管理员）
4. 包含include和extend关系

---

### 会话41：各模块算法描述与流程图

**【用户原始提示词】**（陆续请求）：

> 1. 5.2 律师信息展示与领域筛选模块 5.2.1 模块算法描述及流程图
> 2. 5.3 在线咨询与图文沟通模块 5.3.1 模块算法描述及时序图（或流程图）
> 3. 5.4 案件委托与合同管理模块 5.4.1 模块算法描述及流程图（案件委托与合同管理模块通过状态机控制业务流转...）
> 4. 5.5 法律知识库与案例检索模块 5.5.1 模块算法描述及流程图
> 5. 5.7 咨询数据统计与案件类型分析模块 5.7.1 模块算法描述及流程图
> 6. 5.8 AI法律知识问答模块 5.8.1 模块算法描述及流程图
>
> 简略一点回答 / 用文字简单描述算法 / 简单一点（多次要求精简版）
>
> 3.2 系统技术架构设计 技术架构：从技术层面描述，主要是分层模型...这是实验报告中的内容扫描整个项目我需要你根据实际完成这题

**用户陆续请求的实验报告内容**：
1. 5.2 律师信息展示与领域筛选模块 - 算法描述及流程图
2. 5.3 在线咨询与图文沟通模块 - 算法描述及时序图
3. 5.4 案件委托与合同管理模块 - 算法描述及流程图
4. 5.5 法律知识库与案例检索模块 - 算法描述及流程图
5. 5.7 咨询数据统计与案件类型分析模块 - 算法描述及流程图
6. 5.8 AI法律知识问答模块 - 算法描述及流程图

**每个模块输出内容**：
- 核心算法文字描述
- PlantUML流程图/时序图
- 数据库表结构
- 技术特点表格

---

## 项目技术架构总览

### 后端技术栈
| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.9+ | 开发语言 |
| Flask | 2.3.3 | Web框架 |
| Flask-SQLAlchemy | 3.1.1 | ORM框架 |
| Flask-JWT-Extended | 4.5.3 | JWT认证 |
| Flask-CORS | 4.0.0 | 跨域支持 |
| bcrypt | 4.0.1 | 密码加密 |
| MySQL | 8.0+ | 数据库 |
| PyMySQL | - | MySQL驱动 |
| requests | - | HTTP客户端（AI接口） |
| python-dotenv | - | 环境变量管理 |

### 前端技术栈
| 技术 | 版本 | 用途 |
|------|------|------|
| Vue | 3.4+ | 前端框架 |
| Vite | 5.x | 构建工具 |
| Vue Router | 4.x | 路由管理 |
| Pinia | 2.x | 状态管理 |
| Element Plus | 2.4.x | UI组件库 |
| Axios | 1.6.x | HTTP客户端 |
| ECharts | 5.4.x | 图表库 |

### 核心功能模块（7大模块，40+用例）
1. 认证模块（注册、登录、信息管理）
2. 律师服务模块（列表、详情、筛选、编辑）
3. 法律知识检索模块（判例检索、相似匹配、知识库）
4. 咨询会话模块（创建、消息、轮询、结束）
5. 案件委托模块（委托、状态流转、合同管理）
6. AI法律问答模块（流式对话、RAG检索、文件上传）
7. 数据统计模块（平台统计、律师统计、用户统计）

---

## 关键设计决策记录

| 决策点 | 方案 | 原因 |
|--------|------|------|
| 实时通信 | 轮询（3秒）而非WebSocket | 降低服务端复杂度，满足基本需求 |
| 全文检索 | MySQL FULLTEXT + ngram | 无需引入ES，满足中小规模需求 |
| 相似匹配 | 四层加权（关键词35%+语义35%+要素15%+全文15%） | 兼顾准确性和可解释性 |
| 状态流转 | 状态机模式，严格校验 | 防止非法状态变更 |
| 权限控制 | JWT claims + 路由守卫 + 接口装饰器 | 前后端双重校验 |
| 文件存储 | UUID命名 + 年月目录 + 格式/大小校验 | 安全、可管理、防冲突 |
| AI流式输出 | SSE + 标点分段 | 打字机效果，用户体验好 |
| RAG检索 | 语义向量+关键词混合召回 | 兼顾召回率和准确率 |

---

## 项目文件结构

```
law-consult-system/
├── law-platform-backend/          # 后端项目
│   ├── app/
│   │   ├── __init__.py            # 应用工厂
│   │   ├── config.py              # 配置文件
│   │   ├── models/                # 数据模型
│   │   │   ├── user.py            # 用户/律师模型
│   │   │   ├── consult.py         # 咨询模型
│   │   │   ├── contract.py        # 委托模型
│   │   │   ├── case.py            # 判例/知识模型
│   │   │   └── ai_chat.py         # AI对话模型
│   │   ├── routes/                # 路由模块
│   │   │   ├── auth.py            # 认证
│   │   │   ├── lawyer.py          # 律师
│   │   │   ├── consult.py         # 咨询
│   │   │   ├── contract.py        # 委托
│   │   │   ├── case.py            # 案例/知识
│   │   │   ├── stats.py           # 统计
│   │   │   └── ai_chat.py         # AI问答
│   │   └── utils/                 # 工具类
│   │       ├── response.py        # 统一响应
│   │       ├── exception.py       # 异常处理
│   │       └── auth_decorator.py  # 权限装饰器
│   ├── uploads/                   # 上传文件
│   ├── init_db.py                 # 数据库初始化
│   ├── requirements.txt           # 依赖清单
│   └── .env                       # 环境变量
│
├── law-platform-frontend/         # 前端项目
│   ├── src/
│   │   ├── views/                 # 页面组件
│   │   │   ├── GuestHome.vue      # 游客首页
│   │   │   ├── Login.vue          # 登录
│   │   │   ├── Register.vue       # 注册
│   │   │   ├── Home.vue           # 首页
│   │   │   ├── LawyerList.vue     # 律师列表
│   │   │   ├── LawyerDetail.vue   # 律师详情
│   │   │   ├── Consult.vue        # 在线咨询
│   │   │   ├── CaseSearch.vue     # 案例检索
│   │   │   ├── Contract.vue       # 委托管理
│   │   │   ├── EntrustProgress.vue# 委托进展
│   │   │   ├── AiChat.vue         # AI问答
│   │   │   ├── Stats.vue          # 数据统计
│   │   │   ├── AdminConsult.vue   # 管理员咨询
│   │   │   ├── UserCenter.vue     # 个人中心
│   │   │   └── IncomeStatistics.vue# 收益统计
│   │   ├── components/            # 公共组件
│   │   │   ├── Layout.vue         # 后台布局
│   │   │   └── GuestLayout.vue    # 游客布局
│   │   ├── store/                 # 状态管理
│   │   ├── router/                # 路由配置
│   │   └── api/                   # API封装
│   └── vite.config.js
│
├── start.bat                      # 一键启动脚本
├── stop.bat                       # 一键停止脚本
└── .vscode/tasks.json             # VS Code任务配置
```

---

## 开发方式总结

本项目采用**AI辅助全栈开发模式**，通过自然语言交互驱动整个开发流程：

**开发特点**：
1. **需求驱动**：用户用自然语言描述需求，AI理解并转化为代码实现
2. **迭代优化**：先实现基础功能，再逐步完善细节和优化性能
3. **快速反馈**：发现Bug立即修复，形成开发→测试→修复闭环
4. **全栈覆盖**：从后端API到前端页面，从数据库设计到UI样式，AI全程参与
5. **文档同步**：代码开发与文档撰写同步进行

**AI交互模式**：
- 明确的技术栈规范（Flask + Vue + MySQL）
- 严格的视觉规范（蓝白主题、#165DFF主色调、8px圆角）
- 详细的接口规范（统一响应格式、参数命名一致）
- 清晰的权限划分（游客/用户/律师/管理员四级权限）

---

*文档生成时间：2026年7月4日*
*项目开发周期：2026年6月24日 - 2026年7月4日（约11天）*
