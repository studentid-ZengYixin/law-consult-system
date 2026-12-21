<template>
    <div class="consult-chat-container">
      <div class="chat-header card">
        <router-link to="/consult" class="back-btn">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </router-link>
        <div class="chat-info">
          <h3>{{ sessionInfo.other_user?.real_name || '律师' }}</h3>
          <span class="status">{{ sessionInfo.status === 'ongoing' ? '进行中' : '已结束' }}</span>
        </div>
      </div>

      <div class="chat-messages card" ref="messagesContainer">
        <div v-for="msg in messageList" :key="msg.id" class="message-item" :class="msg.sender_type">
          <el-avatar :size="40" class="avatar">
            <el-icon><UserFilled /></el-icon>
          </el-avatar>
          <div class="message-content">
            <div class="message-bubble">
              <img v-if="msg.image_url" :src="msg.image_url" class="message-image" />
              <span>{{ msg.content }}</span>
            </div>
            <span class="message-time">{{ msg.create_time }}</span>
          </div>
        </div>
      </div>

      <div class="chat-input card" v-if="sessionInfo.status === 'ongoing'">
        <el-input
          v-model="messageContent"
          type="textarea"
          :rows="3"
          placeholder="输入消息..."
          @keyup.enter.ctrl="handleSend"
        />
        <div class="input-actions">
          <el-upload
            :action="`/api/consult/message/send`"
            :show-file-list="false"
            :before-upload="beforeImageUpload"
            :http-request="handleImageUpload"
          >
            <el-button :icon="Picture" circle />
          </el-upload>
          <el-button type="primary" @click="handleSend" :disabled="!messageContent.trim()">
            发送
          </el-button>
        </div>
      </div>
      <div v-else class="chat-ended card">
        <span>会话已结束，无法发送新消息</span>
      </div>
    </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

const route = useRoute()

const sessionInfo = ref({})
const messageList = ref([])
const messageContent = ref('')
const messagesContainer = ref(null)

// 轮询状态：自适应间隔 + 后台暂停 + 防并发叠加（理由同 Consult.vue）
const POLL_MIN_INTERVAL = 3000
const POLL_MAX_INTERVAL = 15000
let timer = null
let pollInterval = POLL_MIN_INTERVAL
let pollingActive = false
let pollInFlight = false

const messageSignature = () => {
  const last = messageList.value[messageList.value.length - 1]
  return last ? `${messageList.value.length}:${last.id}:${last.create_time}` : '0'
}

const fetchMessages = async () => {
  try {
    const data = await request.get('/consult/message/list', {
      params: {
        session_id: route.params.sessionId,
        page: 1,
        page_size: 100
      }
    })
    const before = messageSignature()
    messageList.value = data.list.reverse()
    nextTick(() => {
      scrollToBottom()
    })
    return messageSignature() !== before
  } catch (e) {
    console.error('获取消息列表失败', e)
    return false
  }
}

const fetchSessionInfo = async () => {
  try {
    const data = await request.get('/consult/session/list')
    const session = data.list.find(s => s.session_id === parseInt(route.params.sessionId))
    if (session) {
      sessionInfo.value = session
    }
  } catch (e) {
    console.error('获取会话信息失败', e)
  }
}

const handleSend = async () => {
  if (!messageContent.value.trim()) return

  try {
    await request.post('/consult/message/send', {
      session_id: route.params.sessionId,
      content: messageContent.value
    })
    messageContent.value = ''
    fetchMessages()
  } catch (e) {
    console.error('发送消息失败', e)
  }
}

const handleImageUpload = async (options) => {
  const formData = new FormData()
  formData.append('session_id', route.params.sessionId)
  formData.append('image', options.file)

  try {
    await request.post('/consult/message/send', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    fetchMessages()
  } catch (e) {
    ElMessage.error('图片上传失败')
  }
}

const beforeImageUpload = (file) => {
  const isImage = ['image/jpeg', 'image/png', 'image/gif'].includes(file.type)
  const isLt5M = file.size / 1024 / 1024 < 5

  if (!isImage) {
    ElMessage.error('只能上传 JPG/PNG/GIF 格式的图片')
    return false
  }
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过 5MB')
    return false
  }
  return true
}

const scrollToBottom = () => {
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
  }
}

const scheduleNextPoll = (delay) => {
  if (timer) clearTimeout(timer)
  if (!pollingActive) return
  timer = setTimeout(pollOnce, delay)
}

const pollOnce = async () => {
  if (!pollingActive) return
  if (document.hidden) {
    scheduleNextPoll(POLL_MAX_INTERVAL)
    return
  }
  if (pollInFlight) {
    scheduleNextPoll(pollInterval)
    return
  }
  pollInFlight = true
  let changed = false
  try {
    changed = await fetchMessages()
  } finally {
    pollInFlight = false
  }
  pollInterval = changed
    ? POLL_MIN_INTERVAL
    : Math.min(POLL_MAX_INTERVAL, Math.round(pollInterval * 1.5))
  scheduleNextPoll(pollInterval)
}

const handleVisibilityChange = () => {
  if (!pollingActive) return
  if (document.hidden) {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
  } else {
    pollInterval = POLL_MIN_INTERVAL
    scheduleNextPoll(0)
  }
}

onMounted(() => {
  fetchMessages()
  fetchSessionInfo()
  pollingActive = true
  pollInterval = POLL_MIN_INTERVAL
  document.addEventListener('visibilitychange', handleVisibilityChange)
  scheduleNextPoll(POLL_MIN_INTERVAL)
})

onUnmounted(() => {
  pollingActive = false
  if (timer) {
    clearTimeout(timer)
    timer = null
  }
  document.removeEventListener('visibilitychange', handleVisibilityChange)
})
</script>

<style scoped>
.consult-chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
  gap: 16px;
}

.chat-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
}

.back-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #606266;
  text-decoration: none;
}

.back-btn:hover {
  color: #165DFF;
}

.chat-info h3 {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.status {
  font-size: 12px;
  color: #67c23a;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.message-content {
  max-width: 70%;
}

.message-bubble {
  padding: 12px 16px;
  border-radius: 8px;
  background: #f5f7fa;
  font-size: 14px;
  color: #303133;
}

.message-item.user .message-bubble {
  background: #165DFF;
  color: #ffffff;
}

.message-image {
  max-width: 200px;
  border-radius: 4px;
  margin-bottom: 8px;
}

.message-time {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.chat-input {
  padding: 16px;
}

.input-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 12px;
}

.chat-ended {
  padding: 20px;
  text-align: center;
  color: #909399;
}
</style>
