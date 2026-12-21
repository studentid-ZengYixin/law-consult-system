<template>
    <div class="consult-container">
      <!-- 左侧：会话列表 -->
      <div class="session-panel">
        <div class="panel-header">
          <div class="header-title">
            <span class="title-accent"></span>
            <span class="title-text">我的咨询</span>
          </div>
          <el-button :icon="Refresh" text @click="fetchSessionList">刷新</el-button>
        </div>

        <div class="session-list" v-loading="sessionLoading">
          <!-- 骨架屏 -->
          <template v-if="sessionLoading">
            <div v-for="i in 4" :key="i" class="session-item skeleton-item">
              <el-skeleton :rows="2" animated />
            </div>
          </template>

          <!-- 空状态 -->
          <el-empty v-else-if="sessionList.length === 0" description="暂无咨询会话" :image-size="80" />

          <!-- 会话列表 -->
          <div
            v-else
            v-for="session in sessionList"
            :key="session.session_id"
            class="session-item"
            :class="{ active: currentSessionId === session.session_id, closed: session.status === 'closed' }"
            @click="handleSessionClick(session)"
          >
            <el-avatar :size="44" :src="getFullImgUrl(session.other_user?.avatar)" class="session-avatar">
              <el-icon :size="20"><UserFilled /></el-icon>
            </el-avatar>
            <div class="session-info">
              <div class="session-top">
                <span class="session-name">{{ session.other_user?.real_name || '未知用户' }}</span>
                <span class="role-tag" :class="'role-' + session.other_user?.role">{{ getRoleText(session.other_user?.role) }}</span>
                <span class="session-time">{{ formatTime(session.last_msg_time) }}</span>
              </div>
              <div class="session-bottom">
                <span class="session-preview">{{ session.last_message || '暂无消息' }}</span>
                <el-badge
                  v-if="session.unread_count > 0"
                  :value="session.unread_count"
                  :max="99"
                  class="unread-badge"
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：聊天窗口 -->
      <div class="chat-panel">
        <!-- 无选中会话 -->
        <div v-if="!currentSessionId" class="chat-empty">
          <el-empty description="请选择要咨询的会话" />
        </div>

        <!-- 聊天内容 -->
        <template v-else>
          <!-- 顶部信息栏 -->
          <div class="chat-header">
            <div class="chat-user-info">
              <el-avatar :size="40" :src="getFullImgUrl(currentSession?.other_user?.avatar)">
                <el-icon :size="18"><UserFilled /></el-icon>
              </el-avatar>
              <div class="user-detail">
                <span class="user-name">{{ currentSession?.other_user?.real_name || '未知用户' }}</span>
                <span class="role-tag" :class="'role-' + currentSession?.other_user?.role">{{ getRoleText(currentSession?.other_user?.role) }}</span>
              </div>
            </div>
            <el-button
              v-if="currentSession?.status === 'ongoing'"
              text
              @click="handleEndSession"
            >
              结束会话
            </el-button>
            <el-tag v-else type="info">会话已结束</el-tag>
          </div>

          <!-- 消息区域 -->
          <div class="chat-messages" ref="messagesContainer">
            <!-- 加载状态 -->
            <div v-if="messageLoading" class="messages-loading">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>加载中...</span>
            </div>

            <!-- 无消息 -->
            <el-empty v-else-if="messageList.length === 0" description="发起咨询后即可开始沟通" :image-size="60" />

            <!-- 消息列表 -->
            <template v-else>
              <div
                v-for="msg in messageList"
                :key="msg.id"
                class="message-item"
                :class="{ mine: isMyMessage(msg) }"
              >
                <el-avatar :size="36" :src="getFullImgUrl(msg.sender_avatar)" class="message-avatar">
                  <el-icon :size="16"><UserFilled /></el-icon>
                </el-avatar>
                <div class="message-content">
                  <div class="message-bubble" :class="{ mine: isMyMessage(msg) }">
                    <img v-if="getFullImgUrl(msg.image_url)" :src="getFullImgUrl(msg.image_url)" class="message-image" @click="previewImage(getFullImgUrl(msg.image_url))" @error="(e) => handleImageError(e, msg.image_url)" />
                    <span v-if="msg.content">{{ msg.content }}</span>
                  </div>
                  <span class="message-time">{{ formatMessageTime(msg.create_time) }}</span>
                </div>
              </div>
            </template>
          </div>

          <!-- 输入区域 -->
          <div class="chat-input-area" :class="{ disabled: currentSession?.status === 'closed' }">
            <div v-if="currentSession?.status === 'closed'" class="input-disabled-tip">
              该会话已结束，无法发送新消息
            </div>
            <template v-else>
              <div class="input-toolbar">
                <el-upload
                  :action="'/api/consult/message/send'"
                  :show-file-list="false"
                  :before-upload="beforeImageUpload"
                  :http-request="handleImageUpload"
                  :disabled="currentSession?.status === 'closed'"
                >
                  <el-button :icon="Picture" text>图片</el-button>
                </el-upload>
              </div>
              <div class="input-main">
                <el-input
                  v-model="messageContent"
                  type="textarea"
                  :rows="3"
                  :placeholder="currentSession?.status === 'closed' ? '' : '请输入咨询内容...'"
                  :disabled="currentSession?.status === 'closed'"
                  resize="none"
                  @keydown="handleKeyDown"
                />
                <div class="image-preview" v-if="previewFile">
                  <img :src="previewBlobUrl" class="preview-img" />
                  <span>{{ previewFile.name }}</span>
                  <el-icon @click="removePreviewFile"><Close /></el-icon>
                </div>
              </div>
              <div class="input-footer">
                <span class="input-tip">按 Enter 发送，Shift+Enter 换行</span>
                <el-button type="primary" :disabled="!canSend" @click="handleSendMessage">
                  发送
                </el-button>
              </div>
            </template>
          </div>
        </template>
      </div>

      <!-- 结束会话确认弹窗 -->
      <el-dialog v-model="endDialogVisible" title="确认结束会话" width="400px">
        <p>确定要结束当前咨询会话吗？结束后将无法再发送消息。</p>
        <template #footer>
          <el-button @click="endDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="confirmEndSession">确认结束</el-button>
        </template>
      </el-dialog>

      <!-- 图片预览弹窗 -->
      <el-dialog v-model="previewVisible" title="图片预览" width="800px">
        <img :src="previewImageUrl" style="max-width: 100%;" />
      </el-dialog>
    </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Refresh, Picture, Close, UserFilled, Loading } from '@element-plus/icons-vue'
import { useUserStore } from '@/store/user'
import request, { getFullUploadImg } from '@/api/request'

const route = useRoute()

const userStore = useUserStore()

// ========== 状态 ==========
const sessionList = ref([])
const currentSessionId = ref(null)
const messageList = ref([])
const messageContent = ref('')
const previewFile = ref(null)
const sessionLoading = ref(false)
const messageLoading = ref(false)
const endDialogVisible = ref(false)
const previewVisible = ref(false)
const previewImageUrl = ref('')
const uploadLoading = ref(false)
const previewBlobUrl = ref('')

const messagesContainer = ref(null)

// 错误提示节流
const lastImageErrorTime = {}

// ========== 计算属性 ==========
const currentSession = computed(() => {
  return sessionList.value.find(s => s.session_id === currentSessionId.value)
})

const canSend = computed(() => {
  return (messageContent.value.trim() || previewFile.value) && currentSession.value?.status === 'ongoing'
})

// ========== 方法 ==========

/**
 * 获取完整图片URL（使用全局工具函数）
 */
const getFullImgUrl = (path) => {
  return getFullUploadImg(path)
}

const getRoleText = (role) => {
  const map = {
    user: '用户',
    lawyer: '律师',
    admin: '管理员'
  }
  return map[role] || '用户'
}

/**
 * 图片加载失败处理
 */
const handleImageError = (e, imageUrl) => {
  const now = Date.now()
  if (!lastImageErrorTime[imageUrl] || now - lastImageErrorTime[imageUrl] > 3000) {
    lastImageErrorTime[imageUrl] = now
    ElMessage.warning('图片加载失败')
  }
  e.target.style.display = 'none'
}

/**
 * 判断消息是否为当前用户发送
 */
const isMyMessage = (msg) => {
  return msg.sender_type === (userStore.isLawyer ? 'lawyer' : 'user')
}

/**
 * 格式化时间（显示相对时间）
 */
const formatTime = (time) => {
  if (!time) return ''
  const date = new Date(time)
  const now = new Date()
  const diffDays = Math.floor((now - date) / (1000 * 60 * 60 * 24))

  if (diffDays === 0) {
    return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  } else if (diffDays === 1) {
    return '昨天'
  } else if (diffDays < 7) {
    return `${diffDays}天前`
  } else {
    return date.toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit' })
  }
}

/**
 * 格式化消息时间
 */
const formatMessageTime = (time) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

/**
 * 滚动到底部
 */
const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

/**
 * 获取会话列表
 */
const fetchSessionList = async () => {
  sessionLoading.value = true
  try {
    const data = await request.get('/consult/session/list', {
      params: { page: 1, page_size: 100 }
    })
    sessionList.value = data.list || []

    // 优先从路由参数获取会话ID并选中
    const routeSessionId = route.params.sessionId
    if (routeSessionId) {
      const targetSession = sessionList.value.find(
        s => s.session_id === parseInt(routeSessionId)
      )
      if (targetSession) {
        handleSessionClick(targetSession)
        return
      }
    }

    // 默认选中第一个
    if (sessionList.value.length > 0 && !currentSessionId.value) {
      handleSessionClick(sessionList.value[0])
    }
  } catch (e) {
    console.error('获取会话列表失败', e)
  } finally {
    sessionLoading.value = false
  }
}

/**
 * 获取消息列表
 */
const fetchMessageList = async () => {
  if (!currentSessionId.value) return

  messageLoading.value = true
  try {
    const data = await request.get('/consult/message/list', {
      params: {
        session_id: currentSessionId.value,
        page: 1,
        page_size: 100
      }
    })
    messageList.value = data.list || []
    scrollToBottom()
  } catch (e) {
    console.error('获取消息列表失败', e)
  } finally {
    messageLoading.value = false
  }
}

/**
 * 标记消息已读（消息列表接口已自动标记已读，此处仅做本地状态更新）
 */
const markAsRead = async () => {
  if (!currentSessionId.value) return
  // 消息列表接口已自动标记已读，无需单独调用接口
}

/**
 * 点击会话
 */
const handleSessionClick = async (session) => {
  // 清空图片错误计时器，避免切换会话时触发历史报错弹窗
  Object.keys(lastImageErrorTime).forEach(key => delete lastImageErrorTime[key])
  
  currentSessionId.value = session.session_id
  await fetchMessageList()
  await markAsRead()
  // 更新本地未读数
  session.unread_count = 0
}

/**
 * 轮询获取最新消息（自适应间隔 + 后台暂停 + 防并发叠加）
 *
 * 改造原因：
 *   1. 原实现固定 3s 一次 setInterval，即使用户长时间没新消息也照拉，
 *      一个标签页挂一小时就是 1200 次会话列表请求；
 *   2. 浏览器标签页切到后台仍然全速轮询，浪费流量和服务器配额；
 *   3. 网络慢时 setInterval 会让请求叠加，返回顺序错乱还会造成消息闪烁。
 * 现在：有新消息回到 3s，无变化逐步退避到 15s；页面隐藏时降频到 15s 且不拉消息；
 *      同一时刻只允许一个轮询请求在飞；回到前台立即拉一次。
 */
const POLL_MIN_INTERVAL = 3000
const POLL_MAX_INTERVAL = 15000

let pollingTimer = null
let pollInterval = POLL_MIN_INTERVAL
let pollingActive = false
let pollInFlight = false

const scheduleNextPoll = (delay) => {
  if (pollingTimer) clearTimeout(pollingTimer)
  if (!pollingActive) return
  pollingTimer = setTimeout(pollOnce, delay)
}

/**
 * 单次轮询：拉会话列表，必要时拉当前会话消息
 * @returns {Promise<Boolean>} 是否发现新数据（用于决定下次间隔）
 */
const pollOnce = async () => {
  if (!pollingActive) return false
  if (document.hidden) {
    // 后台标签页不请求接口，等回到前台由 visibilitychange 唤醒
    scheduleNextPoll(POLL_MAX_INTERVAL)
    return false
  }
  if (pollInFlight) {
    // 上一次还没回来，本轮跳过，避免请求叠加
    scheduleNextPoll(pollInterval)
    return false
  }

  pollInFlight = true
  let changed = false
  try {
    const data = await request.get('/consult/session/list', {
      params: { page: 1, page_size: 100 }
    })
    const newSessionList = data.list || []
    sessionList.value = newSessionList

    if (currentSessionId.value) {
      const currentSession = newSessionList.find(s => s.session_id === currentSessionId.value)
      if (currentSession && currentSession.status !== 'closed') {
        const myLastMsg = messageList.value[messageList.value.length - 1]
        if (!myLastMsg || currentSession.last_msg_time !== myLastMsg.create_time) {
          await fetchMessageList()
          changed = true
        }
      }
    }
  } catch (e) {
    console.error('轮询失败', e)
  } finally {
    pollInFlight = false
  }

  // 有新数据立刻恢复高频；长时间无变化则指数退避，最长 15s
  pollInterval = changed
    ? POLL_MIN_INTERVAL
    : Math.min(POLL_MAX_INTERVAL, Math.round(pollInterval * 1.5))
  scheduleNextPoll(pollInterval)
  return changed
}

/**
 * 页面可见性变化：回到前台立即拉一次并恢复高频，切到后台停止请求
 */
const handleVisibilityChange = () => {
  if (!pollingActive) return
  if (document.hidden) {
    if (pollingTimer) {
      clearTimeout(pollingTimer)
      pollingTimer = null
    }
  } else {
    pollInterval = POLL_MIN_INTERVAL
    scheduleNextPoll(0)
  }
}

/**
 * 启动轮询
 */
const startPolling = () => {
  if (pollingActive) return
  pollingActive = true
  pollInterval = POLL_MIN_INTERVAL
  document.addEventListener('visibilitychange', handleVisibilityChange)
  scheduleNextPoll(POLL_MIN_INTERVAL)
}

/**
 * 停止轮询
 */
const stopPolling = () => {
  pollingActive = false
  if (pollingTimer) {
    clearTimeout(pollingTimer)
    pollingTimer = null
  }
  document.removeEventListener('visibilitychange', handleVisibilityChange)
}

/**
 * 发送消息
 */
const handleSendMessage = async () => {
  if (!canSend.value) {
    ElMessage.warning('请输入消息内容或上传图片')
    return
  }

  const formData = new FormData()
  formData.append('session_id', currentSessionId.value)

  if (messageContent.value.trim()) {
    formData.append('content', messageContent.value.trim())
  }

  if (previewFile.value) {
    formData.append('image', previewFile.value)
  }

  try {
    await request.post('/consult/message/send', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })

    // 清空输入
    messageContent.value = ''
    previewFile.value = null

    // 重新获取消息
    await fetchMessageList()

    // 更新会话列表
    await fetchSessionList()
  } catch (e) {
    console.error('发送消息失败', e)
  }
}

/**
 * 结束会话
 */
const handleEndSession = () => {
  endDialogVisible.value = true
}

/**
 * 确认结束会话
 */
const confirmEndSession = async () => {
  try {
    await request.put(`/consult/session/close/${currentSessionId.value}`)
    ElMessage.success('会话已结束')
    endDialogVisible.value = false
    await fetchSessionList()
  } catch (e) {
    console.error('结束会话失败', e)
  }
}

/**
 * 图片上传前校验
 */
const beforeImageUpload = (file) => {
  const isImage = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif'].includes(file.type)
  const isLt5M = file.size / 1024 / 1024 < 5

  if (!isImage) {
    ElMessage.error('只能上传 JPG/PNG/GIF 格式的图片')
    return false
  }
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过 5MB')
    return false
  }

  previewFile.value = file
  // 生成预览URL
  const reader = new FileReader()
  reader.onload = (e) => {
    previewBlobUrl.value = e.target.result
  }
  reader.readAsDataURL(file)
  return false // 阻止默认上传
}

/**
 * 自定义图片上传
 */
const handleImageUpload = async (options) => {
  // 图片已通过 beforeImageUpload 校验并存储在 previewFile
  // 发送时一并发送
}

/**
 * 移除预览图片
 */
const removePreviewFile = () => {
  previewFile.value = null
  previewBlobUrl.value = ''
}

/**
 * 预览图片
 */
const previewImage = (url) => {
  previewImageUrl.value = url
  previewVisible.value = true
}

/**
 * 处理键盘事件
 */
const handleKeyDown = (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSendMessage()
  }
}

// ========== 生命周期 ==========
onMounted(() => {
  fetchSessionList()
  startPolling()
})

watch(
  () => route.params.sessionId,
  (newSessionId) => {
    if (!newSessionId) return
    const targetSession = sessionList.value.find(
      s => s.session_id === parseInt(newSessionId)
    )
    if (targetSession) {
      handleSessionClick(targetSession)
    } else {
      fetchSessionList()
    }
  }
)

onUnmounted(() => {
  stopPolling()
})
</script>

<style scoped>
.consult-container {
  display: flex;
  height: calc(100vh - 100px);
  background: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}

/* 左侧会话面板 */
.session-panel {
  width: 300px;
  background: #ffffff;
  border-right: 1px solid #f0f0f0;
  display: flex;
  flex-direction: column;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.header-title {
  display: flex;
  align-items: center;
}

.title-accent {
  width: 4px;
  height: 18px;
  background: #165DFF;
  border-radius: 2px;
  margin-right: 8px;
}

.title-text {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px 0;
}

.session-item {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  cursor: pointer;
  transition: all 0.2s;
  border-left: 3px solid transparent;
}

.session-item:hover {
  background: #f5f7fa;
}

.session-item.active {
  background: #ecf2ff;
  border-left-color: #165DFF;
}

.session-item.closed {
  opacity: 0.6;
}

.session-item.closed .session-name,
.session-item.closed .session-preview {
  text-decoration: line-through;
}

.skeleton-item {
  padding: 16px;
}

.session-avatar {
  flex-shrink: 0;
  margin-right: 12px;
}

.session-info {
  flex: 1;
  min-width: 0;
}

.session-top {
  display: flex;
  align-items: center;
  margin-bottom: 4px;
  gap: 6px;
}

.session-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex-shrink: 1;
}

.role-tag {
  display: inline-block;
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
  margin-left: 6px;
  flex-shrink: 0;
  line-height: 1.4;
}

.role-user {
  background: #e5e7eb;
  color: #4b5563;
}

.role-lawyer {
  background: #dbeafe;
  color: #165DFF;
}

.role-admin {
  background: #fee2e2;
  color: #f56c6c;
}

.session-time {
  font-size: 12px;
  color: #909399;
  flex-shrink: 0;
  margin-left: auto;
}

.session-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.session-preview {
  font-size: 12px;
  color: #909399;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  flex: 1;
}

.unread-badge {
  flex-shrink: 0;
  margin-left: 8px;
}

/* 右侧聊天面板 */
.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #ffffff;
}

.chat-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 20px;
  border-bottom: 1px solid #f0f0f0;
}

.chat-user-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.user-detail {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.user-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

/* 消息区域 */
.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #fafbfc;
}

.messages-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #909399;
  padding: 20px;
}

.message-item {
  display: flex;
  align-items: flex-start;
  margin-bottom: 16px;
}

.message-item.mine {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
  margin: 0 10px;
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
}

.message-item.mine .message-content {
  align-items: flex-end;
}

.message-bubble {
  padding: 10px 14px;
  border-radius: 8px;
  background: #ffffff;
  border: 1px solid #f0f0f0;
  font-size: 14px;
  color: #303133;
  line-height: 1.5;
  word-break: break-word;
}

.message-bubble.mine {
  background: #165DFF;
  border-color: #165DFF;
  color: #ffffff;
}

.message-image {
  max-width: 300px;
  border-radius: 4px;
  cursor: pointer;
  margin-bottom: 8px;
}

.message-time {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* 输入区域 */
.chat-input-area {
  border-top: 1px solid #f0f0f0;
  padding: 12px 20px;
  background: #ffffff;
}

.chat-input-area.disabled {
  background: #f5f7fa;
}

.input-disabled-tip {
  text-align: center;
  color: #909399;
  font-size: 14px;
  padding: 20px;
}

.input-toolbar {
  margin-bottom: 8px;
}

.input-main {
  margin-bottom: 8px;
}

.image-preview {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-top: 8px;
  font-size: 12px;
  color: #606266;
}

.image-preview .preview-img {
  width: 50px;
  height: 50px;
  object-fit: cover;
  border-radius: 4px;
}

.image-preview .el-icon {
  cursor: pointer;
  color: #909399;
}

.image-preview .el-icon:hover {
  color: #f56c6c;
}

.input-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.input-tip {
  font-size: 12px;
  color: #909399;
}
</style>
