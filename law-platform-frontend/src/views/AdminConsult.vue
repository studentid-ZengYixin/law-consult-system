<template>
  <div class="admin-consult-container">
    <div class="consult-container">
      <div class="session-panel">
        <div class="panel-header">
          <div class="header-title">
            <span class="title-accent"></span>
            <span class="title-text">咨询会话管理</span>
          </div>
          <el-button :icon="Refresh" text @click="fetchSessionList">刷新</el-button>
        </div>

        <div class="session-list" v-loading="sessionLoading">
          <template v-if="sessionLoading">
            <div v-for="i in 4" :key="i" class="session-item skeleton-item">
              <el-skeleton :rows="2" animated />
            </div>
          </template>

          <el-empty v-else-if="sessionList.length === 0" description="暂无咨询会话" :image-size="80" />

          <div
            v-else
            v-for="session in sessionList"
            :key="session.session_id"
            class="session-item"
            :class="{ active: currentSessionId === session.session_id, closed: session.status === 'closed' }"
            @click="handleSessionClick(session)"
          >
            <el-avatar :size="44" :src="getFullImgUrl(session.user?.avatar)" class="session-avatar">
              <el-icon :size="20"><UserFilled /></el-icon>
            </el-avatar>
            <div class="session-info">
              <div class="session-top">
                <span class="session-name">{{ session.user?.real_name || '未知用户' }}</span>
                <span class="role-tag role-user">用户</span>
                <span class="session-time">{{ formatTime(session.last_msg_time) }}</span>
              </div>
              <div class="session-middle">
                <span class="lawyer-name">律师：{{ session.lawyer?.real_name || '未知律师' }}</span>
                <span v-if="session.lawyer?.practice_field" class="practice-field">{{ session.lawyer.practice_field }}</span>
              </div>
              <div class="session-bottom">
                <span class="session-preview">{{ session.last_message || '暂无消息' }}</span>
                <span class="msg-count">{{ session.msg_count }}条消息</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="chat-panel">
        <div v-if="!currentSessionId" class="chat-empty">
          <el-empty description="请选择要查看的会话" />
        </div>

        <template v-else>
          <div class="chat-header">
            <div class="chat-user-info">
              <el-avatar :size="40" :src="getFullImgUrl(currentSession?.user?.avatar)">
                <el-icon :size="18"><UserFilled /></el-icon>
              </el-avatar>
              <div class="user-detail">
                <span class="user-name">{{ currentSession?.user?.real_name || '未知用户' }}</span>
                <span class="role-tag role-user">用户</span>
              </div>
            </div>
            <div class="chat-lawyer-info">
              <el-avatar :size="40" :src="getFullImgUrl(currentSession?.lawyer?.avatar)">
                <el-icon :size="18"><UserFilled /></el-icon>
              </el-avatar>
              <div class="lawyer-detail">
                <span class="lawyer-name">{{ currentSession?.lawyer?.real_name || '未知律师' }}</span>
                <span class="role-tag role-lawyer">律师</span>
              </div>
            </div>
            <el-tag v-if="currentSession?.status === 'closed'" type="info">会话已结束</el-tag>
            <el-tag v-else type="success">会话进行中</el-tag>
          </div>

          <div class="chat-messages" ref="messagesContainer">
            <div v-if="messageLoading" class="messages-loading">
              <el-icon class="is-loading"><Loading /></el-icon>
              <span>加载中...</span>
            </div>

            <el-empty v-else-if="messageList.length === 0" description="暂无消息" :image-size="60" />

            <template v-else>
              <div
                v-for="msg in messageList"
                :key="msg.id"
                class="message-item"
                :class="{ mine: msg.sender_type === 'user' }"
              >
                <el-avatar :size="36" :src="getFullImgUrl(msg.sender_info?.avatar)" class="message-avatar">
                  <el-icon :size="16"><UserFilled /></el-icon>
                </el-avatar>
                <div class="message-content">
                  <div class="message-header">
                    <span class="sender-name">{{ msg.sender_info?.real_name || '未知' }}</span>
                    <span class="sender-tag" :class="msg.sender_type === 'user' ? 'tag-user' : 'tag-lawyer'">
                      {{ msg.sender_type === 'user' ? '用户' : '律师' }}
                    </span>
                  </div>
                  <div class="message-bubble" :class="{ mine: msg.sender_type === 'user' }">
                    <img v-if="getFullImgUrl(msg.image_url)" :src="getFullImgUrl(msg.image_url)" class="message-image" @click="previewImage(getFullImgUrl(msg.image_url))" @error="(e) => handleImageError(e, msg.image_url)" />
                    <span v-if="msg.content">{{ msg.content }}</span>
                  </div>
                  <span class="message-time">{{ formatMessageTime(msg.create_time) }}</span>
                </div>
              </div>
            </template>
          </div>
        </template>
      </div>
    </div>

    <el-dialog v-model="previewVisible" title="图片预览" width="800px">
      <img :src="previewImageUrl" style="max-width: 100%;" />
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Refresh, UserFilled, Loading } from '@element-plus/icons-vue'
import request, { getFullUploadImg } from '@/api/request'

const sessionList = ref([])
const currentSessionId = ref(null)
const messageList = ref([])
const sessionLoading = ref(false)
const messageLoading = ref(false)
const previewVisible = ref(false)
const previewImageUrl = ref('')

const messagesContainer = ref(null)

const lastImageErrorTime = {}

const currentSession = computed(() => {
  return sessionList.value.find(s => s.session_id === currentSessionId.value)
})

const getFullImgUrl = (path) => {
  return getFullUploadImg(path)
}

const handleImageError = (e, imageUrl) => {
  const now = Date.now()
  if (!lastImageErrorTime[imageUrl] || now - lastImageErrorTime[imageUrl] > 3000) {
    lastImageErrorTime[imageUrl] = now
    ElMessage.warning('图片加载失败')
  }
  e.target.style.display = 'none'
}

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

const formatMessageTime = (time) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const fetchSessionList = async () => {
  sessionLoading.value = true
  try {
    const data = await request.get('/consult/admin/session/list', {
      params: { page: 1, page_size: 100 }
    })
    sessionList.value = data.list || []

    if (sessionList.value.length > 0 && !currentSessionId.value) {
      handleSessionClick(sessionList.value[0])
    }
  } catch (e) {
    console.error('获取会话列表失败', e)
  } finally {
    sessionLoading.value = false
  }
}

const fetchMessageList = async () => {
  if (!currentSessionId.value) return

  messageLoading.value = true
  try {
    const data = await request.get('/consult/admin/message/list', {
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

const handleSessionClick = async (session) => {
  Object.keys(lastImageErrorTime).forEach(key => delete lastImageErrorTime[key])
  
  currentSessionId.value = session.session_id
  await fetchMessageList()
}

const previewImage = (url) => {
  previewImageUrl.value = url
  previewVisible.value = true
}

onMounted(() => {
  fetchSessionList()
})
</script>

<style scoped>
.admin-consult-container {
  min-height: calc(100vh - 100px);
  background: #f5f7fa;
  padding: 20px;
}

.consult-container {
  display: flex;
  height: calc(100vh - 140px);
  background: #f5f7fa;
  border-radius: 8px;
  overflow: hidden;
}

.session-panel {
  width: 360px;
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
  align-items: flex-start;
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
}

.role-tag {
  display: inline-block;
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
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

.session-time {
  font-size: 12px;
  color: #909399;
  flex-shrink: 0;
  margin-left: auto;
}

.session-middle {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.lawyer-name {
  font-size: 13px;
  color: #606266;
}

.practice-field {
  font-size: 11px;
  color: #165DFF;
  background: #e6f0ff;
  padding: 1px 6px;
  border-radius: 4px;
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

.msg-count {
  font-size: 11px;
  color: #165DFF;
  flex-shrink: 0;
}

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
  padding: 12px 20px;
  border-bottom: 1px solid #f0f0f0;
  gap: 24px;
}

.chat-user-info,
.chat-lawyer-info {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-detail,
.lawyer-detail {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.user-name,
.lawyer-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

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
  margin-bottom: 20px;
}

.message-item.mine {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
  margin: 0 10px;
}

.message-content {
  max-width: 60%;
  display: flex;
  flex-direction: column;
}

.message-item.mine .message-content {
  align-items: flex-end;
}

.message-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
}

.sender-name {
  font-size: 13px;
  color: #606266;
}

.sender-tag {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
}

.tag-user {
  background: #e5e7eb;
  color: #4b5563;
}

.tag-lawyer {
  background: #dbeafe;
  color: #165DFF;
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
</style>