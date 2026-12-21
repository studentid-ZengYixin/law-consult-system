# 在线法律咨询平台 - 前端服务

## 一、项目简介

在线法律咨询平台前端基于 Vue 3 框架开发，采用 Composition API + `<script setup>` 语法，提供简洁专业的法律咨询体验。系统支持律师检索与详情查看、在线实时咨询、案件委托管理、判例智能检索与相似推荐、法律知识库浏览、AI智能问答、数据统计看板等功能。

**核心亮点：**
- AI智能问答：基于DeepSeek大模型的SSE流式对话，支持文件上传和RAG检索增强
- 蓝白主题配色，专业简洁的法律咨询风格
- 实时聊天界面，支持文字+图片消息
- **判例与知识库智能检索：MySQL FULLTEXT 全文索引 + ngram 中文分词
- 相似判例智能推荐：四层加权算法（关键词20% + 语义40% + 要素10% + FULLTEXT30%）
- 两步式相似匹配：全文粗筛 + 加权精排，大数据量仍流畅
- ECharts 数据可视化，平台运营数据一目了然
- 完善的权限控制，三角色（用户/律师/管理员）各司其职，界面差异化展示
- 待办信息模块：律师端显示未读消息/待审核委托/在办案件/收益统计，用户端显示未读回复/委托进展
- 游客首页：未登录用户可浏览律师、判例、知识库等公开内容
- 管理员可查看全平台AI问答记录

## 二、技术栈清单

| 依赖包 | 版本 | 说明 |
|--------|------|------|
| vue | ^3.4.x | 前端框架 |
| vue-router | ^4.x | 路由管理 |
| pinia | ^2.x | 状态管理 |
| axios | ^1.6.x | HTTP 请求库 |
| element-plus | ^2.4.x | UI 组件库 |
| @element-plus/icons-vue | - | Element Plus 图标库 |
| echarts | ^5.4.x | 图表库 |

## 三、环境要求

1. **Node.js 16.x 及以上**
2. **npm 或 yarn 包管理器**

## 四、项目启动步骤

### 步骤1：安装依赖

```bash
cd law-platform-frontend
npm install
```

### 步骤2：启动开发服务

```bash
npm run dev
```

服务启动后访问地址：`http://localhost:5173`

### 步骤3：访问系统

打开浏览器访问 `http://localhost:5173`，进入游客首页或登录页面。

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

### 快捷启动方式

项目根目录提供一键启动脚本：

- **一键启动**：双击 `start.bat`（Windows）或运行 `./start.bat`
- **一键停止**：双击 `stop.bat`（Windows）或运行 `./stop.bat`
- **VS Code 快捷键**：按 `Ctrl + Shift + B` 选择启动/停止任务

## 五、项目结构

```
law-platform-frontend/
├── package.json              # 项目配置和依赖
├── vite.config.js            # Vite 构建配置（包含代理配置）
├── index.html                # HTML 入口文件
└── src/
    ├── main.js               # 项目入口文件
    ├── App.vue               # 根组件
    ├── api/
    │   └── request.js        # Axios 全局封装（SSE支持）
    ├── assets/
    │   └── styles/
    │       └── global.css    # 全局样式和主题色
    ├── components/
    │   ├── Layout.vue        # 全局布局组件（已登录用户）
    │   └── GuestLayout.vue   # 游客布局组件（未登录用户）
    ├── router/
    │   └── index.js          # 路由配置与权限守卫
    ├── store/
    │   └── user.js           # 用户状态 Pinia 仓库
    ├── utils/
    │   └── index.js          # 通用工具方法
    └── views/
        ├── Login.vue          # 登录页
        ├── Register.vue       # 注册页
        ├── GuestHome.vue      # 游客首页（未登录）
        ├── Home.vue           # 用户/律师首页
        ├── AiChat.vue         # AI法律问答（支持文件上传）
        ├── LawyerList.vue     # 律师列表
        ├── LawyerDetail.vue   # 律师详情
        ├── ConsultList.vue    # 咨询会话列表
        ├── ConsultChat.vue    # 咨询聊天页面
        ├── CaseSearch.vue     # 判例检索
        ├── LegalKnowledge.vue # 法律知识库
        ├── Contract.vue       # 案件委托与合同管理
        ├── EntrustList.vue    # 委托列表
        ├── EntrustProgress.vue # 委托进展提醒
        ├── RunningCaseManage.vue # 在办案件管理
        ├── IncomeStatistics.vue # 收益统计（律师）
        ├── UserCenter.vue     # 个人中心
        ├── UserProfile.vue    # 用户资料编辑
        ├── Stats.vue          # 数据统计（管理员）
        └── AdminDashboard.vue # 管理员仪表盘
```

## 六、页面路由

| 路径 | 页面 | 访问权限 | 说明 |
|------|------|----------|------|
| / | 游客首页 | 公开 | 未登录用户可见 |
| /guest-home | 游客首页 | 公开 | 同上 |
| /login | 登录 | 公开 | 用户登录页面 |
| /register | 注册 | 公开 | 用户注册页面 |
| /home | 用户/律师首页 | 登录用户 | 根据角色显示不同内容 |
| /ai-chat | AI法律问答 | 登录用户 | SSE流式对话，支持文件上传 |
| /lawyer/list | 律师列表 | 公开 | 律师检索与筛选 |
| /lawyer/detail/:id | 律师详情 | 公开 | 律师完整信息展示 |
| /consult | 咨询会话列表 | 用户/律师 | 咨询管理入口 |
| /consult/:sessionId | 咨询聊天 | 用户/律师 | 实时聊天界面 |
| /case-search | 判例检索 | 公开 | 关键词检索和相似推荐 |
| /knowledge | 法律知识库 | 公开 | 知识分类与浏览 |
| /contract | 案件委托与合同管理 | 用户/律师 | 委托全流程管理 |
| /entrust-progress | 委托进展提醒 | 用户 | 用户端委托状态 |
| /income-statistics | 收益统计 | 律师 | 律师收益可视化 |
| /user/center | 个人中心 | 登录用户 | 资料管理与安全设置 |
| /stats | 数据统计 | 管理员 | 平台运营数据看板 |

## 七、功能模块

### 7.1 AI法律问答（AiChat.vue）

AI法律问答模块是本系统的核心亮点功能，提供智能化的法律咨询服务。

**功能特性：**

1. **SSE流式对话**
   - 使用 EventSource API 接收流式响应
   - 实时展示AI回复内容，无需等待完整响应
   - 打字机效果，提升用户体验

2. **文件上传功能**
   - 点击上传按钮选择图片或Word文档
   - 支持多文件同时上传
   - 文件预览：图片显示缩略图，文档显示图标
   - 可删除已上传文件
   - 文件限制：单文件10MB，格式png/jpg/jpeg/gif/bmp/doc/docx

3. **RAG检索增强**
   - AI回复时自动引用相关判例和法律知识
   - 显示引用来源：案号、标题、相似度
   - 点击可查看引用详情

4. **历史会话管理**
   - 左侧展示历史问答记录
   - 点击历史会话可快速加载上下文
   - 管理员可查看所有用户的问答记录
   - 清空会话功能

5. **消息展示**
   - 用户消息和AI消息分左右显示
   - 支持图片预览和文档下载
   - 显示消息时间
   - RAG引用以卡片形式展示

**交互流程：**

```
用户输入问题 → (可选)上传文件 → 点击发送
→ SSE流式接收AI回复 → 展示引用来源
→ 保存到历史记录
```

**核心代码示例：**

```javascript
// SSE流式请求
const eventSource = new EventSource(url)
eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data)
  if (data.status === 'streaming') {
    aiMessage.value += data.content
  } else if (data.status === 'completed') {
    sources.value = data.sources
    file_paths.value = data.file_paths
    eventSource.close()
  }
}
```

### 7.2 游客首页（GuestHome）

- 顶部搜索栏：支持关键词搜索判例和法律知识
- 快捷入口：找律师、在线咨询、判例检索、法律知识、AI问答
- 热门律师推荐：展示律师头像和名称，点击弹出详情弹窗
- 经典判例推荐：展示判例标题和摘要，点击弹出详情弹窗
- 法律知识库：展示知识标题和摘要，点击弹出详情弹窗
- 知识分类快捷筛选：10种分类标签，点击跳转对应分类

### 7.3 用户/律师首页（Home）

- 欢迎横幅：根据角色显示不同欢迎语
- 待办信息统计：
  - 律师端：未读咨询消息、待审核委托申请、在办案件数量、收益统计
  - 用户端：未读回复消息、案件委托新进展提醒
- 快捷功能卡片：AI法律问答、案件委托与合同管理、判例检索、法律知识等

### 7.4 律师列表与详情

- 律师分页列表，支持执业领域/地区筛选、关键词搜索、排序
- 律师详情页展示完整执业信息（姓名、律所、执业年限、评分、地区、简介、执业证号等）
- 管理员可编辑律师信息
- 一键发起咨询或委托

### 7.5 在线咨询

- 咨询会话列表：显示所有会话，支持搜索
- 实时聊天界面，消息气泡左右区分
- 支持文字+图片消息
- 3秒轮询机制，自动刷新消息
- 会话结束控制

### 7.6 判例检索

- **关键词全文检索**：基于 MySQL FULLTEXT 索引 + ngram 中文分词，支持中文全文检索
- **相似判例智能推荐**：输入案情描述，自动匹配最相似的历史判例
- **四层加权算法**：关键词匹配(20%) + 语义余弦(40%) + 案情要素(10%) + FULLTEXT(30%)
- **两步式匹配**：FULLTEXT 粗筛 TOP100 + 内存加权精排，大数据量仍保持流畅
- **案件类型筛选**：10 种案件分类，支持快速筛选
- **分页展示**：支持分页浏览，每页显示指定数量
- **判例详情弹窗**：显示案情事实、判决结果、法律依据、相似度等完整信息
- **相似度百分比**：相似推荐结果展示 0-100% 相似度分数

### 7.7 法律知识库

- 知识分类筛选（10种分类）
- 关键词搜索
- 分页展示
- 知识详情弹窗：显示完整知识内容

### 7.8 案件委托与合同管理

- 发起委托、接受/拒绝委托
- 委托状态流转：待确认 → 已接受 → 办理中 → 已完成/已取消
- 合同文件上传下载
- 委托进展提醒页面（用户端）
- 在办案件管理页面（律师端）

### 7.9 收益统计（律师专属）

- 累计收入、本月收入、本年收入统计卡片
- 月度收入柱状图
- 已办结案件列表

### 7.10 个人中心

- 左侧功能菜单：个人资料、账号安全、我的咨询、我的委托
- 个人资料编辑：头像上传、基本信息修改、律师执业信息
- 账号安全：密码修改

### 7.11 数据统计（管理员）

- 咨询概览核心指标
- 近30天咨询趋势折线图
- 案件类型分布饼图
- 律师领域分布柱状图
- 委托状态环形图

## 八、视觉规范

### 8.1 主题色

| 用途 | 色值 |
|------|------|
| 品牌主色 | #165DFF |
| 页面背景 | #f5f7fa |
| 内容卡片 | #ffffff |
| 主标题 | #303133 |
| 正文 | #606266 |
| 辅助文字 | #909399 |

### 8.2 组件规范

- 卡片圆角：8px
- 阴影：浅灰阴影
- 字体：一级标题 20px 加粗，二级标题 16px，正文 14px，辅助文字 12px
- 按钮、选中态、链接统一使用品牌蓝 #165DFF

### 8.3 状态标签配色

| 状态 | 背景色 | 文字色 |
|------|--------|--------|
| 待确认(pending) | #ecf2ff | #165DFF |
| 已接受(accepted) | #165DFF | #ffffff |
| 办理中(processing) | #0e42d2 | #ffffff |
| 已完成(completed) | #e8f7ee | #00b42a |
| 已取消(canceled) | #f2f3f5 | #909399 |

## 九、接口代理

开发环境通过 Vite 代理解决跨域问题：

```javascript
// vite.config.js
server: {
  proxy: {
    '/api': {
      target: 'http://127.0.0.1:5000',
      changeOrigin: true
    },
    '/uploads': {
      target: 'http://127.0.0.1:5000',
      changeOrigin: true
    }
  }
}
```

所有前端请求使用相对路径 `/api/xxx` 和 `/uploads/xxx`，会自动代理到后端服务。

## 十、SSE流式请求实现

AI问答使用 EventSource API 实现 SSE 流式请求：

### 10.1 基本使用

```javascript
const sendMessage = async () => {
  const url = `/api/ai/stream-chat?token=${token}&messages=${encodeURIComponent(JSON.stringify(messages))}&new_query=${encodeURIComponent(query)}`
  
  const eventSource = new EventSource(url)
  
  eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data)
    
    if (data.status === 'streaming') {
      // 逐步追加内容
      currentMessage.content += data.content
    } else if (data.status === 'completed') {
      // 完成，保存消息和引用来源
      currentMessage.sources = data.sources
      currentMessage.file_paths = data.file_paths
      eventSource.close()
    }
  }
  
  eventSource.onerror = (error) => {
    console.error('SSE连接错误:', error)
    eventSource.close()
  }
}
```

### 10.2 文件上传 + SSE

文件上传需要使用 FormData 构建 URL 参数：

```javascript
const sendMessageWithFiles = async () => {
  // 先上传文件，获取路径
  const formData = new FormData()
  uploadFiles.value.forEach(file => {
    formData.append('files', file.file)
  })
  
  // 构建SSE URL（文件路径作为参数）
  const filePaths = await uploadFiles(formData)
  const url = `/api/ai/stream-chat?token=${token}&messages=${...}&new_query=${...}&file_paths=${encodeURIComponent(JSON.stringify(filePaths))}`
  
  // 建立SSE连接
  const eventSource = new EventSource(url)
  // ... 处理响应
}
```

### 10.3 注意事项

- EventSource 只支持 GET 请求，复杂参数需要编码到 URL
- 文件上传实际通过 POST 请求先上传，然后路径作为 SSE 参数
- 监听 `onerror` 处理连接中断
- 使用 `eventSource.close()` 关闭连接，避免内存泄漏

## 十一、状态管理

用户登录状态通过 Pinia 统一管理，并持久化到 localStorage：

```javascript
// store/user.js
const userStore = useUserStore()

// 判断登录状态
userStore.isLoggedIn

// 获取用户角色
userStore.userRole // 'user' | 'lawyer' | 'admin'

// 判断角色
userStore.isUser
userStore.isLawyer
userStore.isAdmin

// 获取Token
userStore.token
```

## 十二、路由守卫

路由守卫实现完整的权限控制逻辑：

1. **公开路由**：`meta.public: true` 的路由直接放行
2. **未登录访问**：跳转到 `/login`，携带当前页面回跳参数
3. **有 token 无角色信息**：调用 `/api/auth/info` 获取用户信息
4. **角色不匹配**：跳转到 `/403`，并单次弹窗提示

**路由配置示例：**

```javascript
{
  path: '/ai-chat',
  component: () => import('../views/AiChat.vue'),
  meta: { requiresAuth: true, roles: ['user', 'lawyer', 'admin'] }
}
```

## 十三、注意事项

1. **Token 持久化**：刷新页面后登录状态自动恢复
2. **路由守卫**：未登录访问受保护路由自动跳转登录页
3. **角色权限**：路由 meta 配置角色数组，无权限用户会被拦截
4. **全局布局**：已登录用户页面嵌套在 Layout 组件内，未登录页面嵌套在 GuestLayout 内
5. **ECharts 图表**：窗口缩放时图表自动调整大小，离开页面时销毁实例防止内存泄漏
6. **搜索防抖**：关键词输入 300ms 后再触发查询，回车/点击搜索按钮立即触发
7. **筛选重置**：案件类型切换、重新搜索时页码自动重置为 1
8. **判例检索**：关键词检索走全文索引，相似推荐走四层加权算法
9. **相似度展示**：仅相似推荐展示相似度百分比，关键词检索不展示
10. **SSE连接**：使用 EventSource API，注意关闭连接避免内存泄漏
11. **文件上传**：AI问答支持图片和Word文档，单文件限制10MB
12. **文件预览**：图片显示缩略图，文档显示图标和文件名
13. **管理员权限**：AI问答历史列表显示所有用户记录，标注提问用户

## 十四、AI问答功能详解

### 14.1 页面布局

```
┌─────────────────────────────────────────────────────┐
│  AI法律问答标题                    [清空会话按钮]    │
├──────────────┬──────────────────────────────────────┤
│              │                                      │
│  历史会话列表 │         消息展示区域                 │
│              │                                      │
│  ┌─────────┐ │  ┌─────────────────────────────────┐ │
│  │ 会话1   │ │  │ 用户消息                        │ │
│  │ 会话2   │ │  │ [上传的图片/文档预览]           │ │
│  │ ...     │ │  │ [RAG引用卡片]                   │ │
│  └─────────┘ │  │ AI消息（流式展示）               │ │
│              │  └─────────────────────────────────┘ │
│              │                                      │
├──────────────┴──────────────────────────────────────┤
│  [上传按钮]  输入框                      [发送按钮]  │
│  ┌───────────────────────────────────────────────┐  │
│  │ 已上传文件预览区（图片缩略图/文档图标）        │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

### 14.2 文件上传组件

```vue
<template>
  <!-- 上传按钮 -->
  <div class="upload-btn">
    <input
      type="file"
      accept="image/*,.doc,.docx"
      multiple
      @change="handleFileSelect"
    />
    <el-icon><Upload /></el-icon>
    上传文件
  </div>
  
  <!-- 已上传文件预览 -->
  <div v-if="uploadFiles.length > 0" class="upload-preview">
    <div v-for="(file, index) in uploadFiles" :key="index">
      <!-- 图片预览 -->
      <img v-if="file.preview" :src="file.preview" />
      <!-- 文档图标 -->
      <div v-else class="doc-icon">
        <el-icon><Document /></el-icon>
        {{ file.name }}
      </div>
      <!-- 删除按钮 -->
      <el-icon class="remove-btn" @click="removeFile(index)">
        <Close />
      </el-icon>
    </div>
  </div>
</template>
```

### 14.3 消息展示组件

```vue
<template>
  <div class="message-item" :class="message.role">
    <!-- 头像 -->
    <div class="avatar">
      <el-icon><User /></el-icon>
    </div>
    
    <!-- 消息内容 -->
    <div class="message-content">
      <!-- 文本内容 -->
      <div class="message-bubble">
        {{ message.content }}
      </div>
      
      <!-- 上传文件展示 -->
      <div v-if="message.file_paths" class="message-files">
        <div v-for="path in message.file_paths">
          <img v-if="isImage(path)" :src="getFileUrl(path)" />
          <a v-else :href="getFileUrl(path)" download>
            <el-icon><Document /></el-icon>
            {{ getFileName(path) }}
          </a>
        </div>
      </div>
      
      <!-- RAG引用来源 -->
      <div v-if="message.sources" class="message-sources">
        <div v-for="source in message.sources" class="source-card">
          <span v-if="source.type === 'case'">
            判例：{{ source.case_number }} - {{ source.title }}
          </span>
          <span v-else>
            知识：{{ source.title }}
          </span>
        </div>
      </div>
      
      <!-- 时间 -->
      <span class="message-time">{{ message.created_at }}</span>
    </div>
  </div>
</template>
```

### 14.4 交互说明

1. **发起对话**
   - 在输入框输入问题
   - 可选：点击上传按钮选择文件
   - 点击发送按钮或按回车发送
   - AI回复以流式方式逐步显示

2. **查看历史**
   - 左侧列表展示历史问答
   - 点击会话项加载完整对话记录
   - 管理员可看到其他用户的问答，并显示用户名

3. **管理文件**
   - 上传后文件显示在预览区
   - 图片显示缩略图，文档显示图标
   - 点击关闭按钮可删除已上传文件
   - 发送后文件保存在服务器，可在消息中查看

4. **查看引用**
   - AI回复下方显示引用来源卡片
   - 判例引用：案号、标题、相似度
   - 知识引用：标题、分类
   - 点击可查看详情

## 十五、判例检索功能说明

### 15.1 两种检索模式

前端判例检索页面提供两种检索方式，后端使用不同算法：

| 模式 | 触发方式 | 后端算法 | 前端展示 |
|------|----------|----------|----------|
| 关键词检索 | 顶部搜索框输入 | MySQL FULLTEXT 全文索引 | 按相关性排序，无百分比 |
| 相似推荐 | 弹窗输入案情 | 四层加权相似度算法 | 相似度百分比 0-100% |

### 15.2 相似推荐交互流程

1. 用户点击「相似判例」按钮
2. 弹出输入框，用户输入案情描述
3. 可选选择案件类型缩小范围
4. 点击「开始匹配」按钮
5. 后端返回 top_n 条相似判例
6. 弹窗展示结果，每条显示：标题、案由、相似度、案情摘要

### 15.3 四层加权相似度算法

```
总分 = 关键词匹配 * 0.20 + 语义余弦 * 0.40 + 案情要素 * 0.10 + FULLTEXT * 0.30
```

- **关键词匹配**（20%）：匹配法律专业术语
- **语义余弦**（40%）：字符 n-gram 词频 + 余弦相似度
- **案情要素**（10%）：当事人/金额/时间等要素
- **FULLTEXT**（30%）：MySQL 全文相关性分数

### 15.4 后端接口

**关键词检索：**
```
GET /api/case/search?keyword=劳动合同&case_type=劳动争议&page=1&page_size=10
```

**相似推荐：**
```
POST /api/case/similar
Body: {
  "content": "案情描述",
  "case_type": "劳动争议",
  "top_n": 5
}
```

## 十六、更新日志

### v3.1.0 - 知识库全文检索 + 待办提醒优化

**新增功能：**
- ✅ 法律知识库搜索升级为 MySQL FULLTEXT 全文索引，与判例检索算法保持一致
- ✅ 待审核委托申请添加红点提醒，与未读咨询消息逻辑一致
- ✅ 查看待审核委托后自动标记已读，红点自动消失

**技术优化：**
- 🔧 前端弹窗打开时自动调用标记已读接口并刷新统计数据

### v3.0.0 - AI智能问答

**新增功能：**
- ✅ AI法律问答页面（AiChat.vue）
- ✅ SSE流式对话实时展示
- ✅ 文件上传功能（图片+Word文档）
- ✅ 文件预览与删除
- ✅ RAG引用来源展示
- ✅ 历史会话管理与切换
- ✅ 管理员查看全平台问答记录
- ✅ 清空会话功能

**技术实现：**
- 🔧 EventSource API 实现SSE流式请求
- 🔧 FormData 文件上传处理
- 🔧 URL参数编码处理复杂参数
- 🔧 文件预览（图片缩略图/文档图标）
- 🔧 消息气泡布局与样式

**代理配置更新：**
- 新增 `/uploads` 代理路径

### v2.0.0 - 全文索引重构 + 性能优化

**新增功能：**
- ✅ 关键词检索升级为 MySQL FULLTEXT 全文索引
- ✅ 相似推荐升级为四层加权相似度算法
- ✅ 两步式相似匹配，大数据量下仍保持流畅
- ✅ 长文本智能关键词提取，提升匹配准确度

**性能优化：**
- 🚀 关键词检索：从 LIKE 模糊查询 → FULLTEXT 全文索引
- 🚀 相似匹配：从全表遍历 → 两步式策略
- 🚀 长文本查询：自动提取关键词，解决长文本匹配不准问题

**前端零改动：**
- CaseSearch.vue 所有页面、按钮、弹窗、标签、分页、样式完全不动
- 相似度仅弹窗展示，顶部搜索无匹配度标签

### v1.0.0 - 初始版本

- Vue 3 + Element Plus 前端基础框架
- 律师列表与详情页
- 在线实时咨询
- 案件委托与合同管理
- 判例检索与法律知识库
- 数据统计与个人中心
- 三角色权限体系（用户/律师/管理员）

## 十七、常见问题 FAQ

**Q: AI问答页面加载很慢？**

A: 可能原因：
1. 后端服务未启动
2. DeepSeek API Key 未配置或无效
3. 网络连接问题
4. 检查浏览器控制台是否有错误

**Q: 文件上传后没有显示预览？**

A: 请检查：
1. 文件格式是否支持
2. 文件大小是否超过10MB
3. 检查浏览器控制台是否有 `isImageFile` 相关错误

**Q: SSE流式响应中断？**

A: 可能原因：
1. 网络连接不稳定
2. 后端服务重启或中断
3. Token 过期，需重新登录

**Q: 管理员看不到其他用户的AI问答？**

A: 请确认：
1. 使用管理员账号登录（admin）
2. 左侧历史列表应显示所有用户问答
3. 检查后端 `/api/ai/chat/history` 接口返回的数据

**Q: 上传的图片无法显示？**

A: 请检查：
1. 后端 `/uploads` 路径是否正确配置代理
2. 文件是否成功保存到服务器
3. 使用浏览器开发者工具检查网络请求

**Q: 前端页面打不开？**

A: 请检查：
1. 后端服务是否启动（端口 5000）
2. 前端服务是否启动（端口 5173）
3. 浏览器地址是否正确（http://localhost:5173）
4. 检查是否有端口冲突

**Q: 判例检索相似度都很低？**

A: 这是正常现象。四层加权算法要求严格匹配，只有内容高度相似的案件才会有高分。可以通过增加关键词、选择正确的案件类型来提高匹配精度。

**Q: 如何清空AI问答历史？**

A: 点击页面右上角的「清空会话」按钮，可清空当前用户的所有问答历史。注意：此操作不可恢复。