<template>
  <div class="ai-chat-container">
    <div class="chat-header card">
      <div class="header-left">
        <div class="title-bar">
          <span class="title-line"></span>
          <div class="title-content">
            <h2 class="main-title">AI法律问答</h2>
            <span class="sub-title">智能法律咨询助手，快速解答各类法律疑问</span>
          </div>
        </div>
      </div>
      <div class="header-right">
        <el-button type="primary" @click="handleClear" :disabled="!messageList.length">
          <el-icon><Delete /></el-icon>
          清空会话
        </el-button>
      </div>
    </div>

    <div class="chat-body">
      <div class="chat-sidebar card">
        <h3 class="sidebar-title">{{ userStore.isAdmin ? '全平台历史会话' : '我的历史会话' }}</h3>
        <div v-if="historySessions.length === 0" class="empty-session">
          <el-icon class="empty-icon"><Message /></el-icon>
          <p>暂无AI问答记录</p>
        </div>
        <div v-else class="session-list">
          <div 
            v-for="session in historySessions" 
            :key="session.id"
            class="session-item"
            :class="{ active: currentSessionId === session.id }"
            @click="loadSession(session)"
          >
            <div v-if="session.user_account" class="session-user">用户：{{ session.user_account }}</div>
            <div class="session-preview">{{ session.preview }}</div>
            <div class="session-time">{{ session.time }}</div>
          </div>
        </div>
      </div>

      <div class="chat-messages card" ref="messagesContainer">
        <div v-if="messageList.length === 0" class="empty-messages">
          <el-icon class="ai-icon"><ChatDotRound /></el-icon>
          <h3>AI法律问答助手</h3>
          <p>输入您的法律问题，我会为您提供专业的法律咨询服务</p>
          <div class="quick-questions">
            <el-button type="primary" plain size="small" @click="quickAsk('劳动合同纠纷如何维权？')">劳动合同纠纷</el-button>
            <el-button type="primary" plain size="small" @click="quickAsk('交通事故责任如何划分？')">交通事故</el-button>
            <el-button type="primary" plain size="small" @click="quickAsk('离婚财产如何分割？')">婚姻家庭</el-button>
            <el-button type="primary" plain size="small" @click="quickAsk('工伤赔偿标准是什么？')">劳动工伤</el-button>
          </div>
        </div>

        <div v-else>
          <div v-for="msg in messageList" :key="msg.id" class="message-item" :class="msg.role">
          <div v-if="msg.role === 'ai'" class="avatar">
            <el-icon class="ai-avatar-icon"><ChatDotRound /></el-icon>
          </div>
          <div v-else class="avatar">
            <el-icon><UserFilled /></el-icon>
          </div>
          <div class="message-content">
            <div class="message-bubble">
              <span>{{ msg.content }}</span>
              <span v-if="msg.user_account && msg.role === 'user' && userStore.isAdmin" class="user-account-tag">提问用户：{{ msg.user_account }}</span>
              <div v-if="msg.file_paths && msg.file_paths.length > 0" class="uploaded-files">
                <div v-for="(filePath, idx) in msg.file_paths" :key="idx" class="file-item">
                  <div v-if="isImage(filePath)" class="image-preview">
                    <img :src="getFileUrl(filePath)" :alt="getFileName(filePath)" />
                  </div>
                  <div v-else class="doc-preview">
                    <el-icon class="doc-icon"><Document /></el-icon>
                    <span>{{ getFileName(filePath) }}</span>
                    <a class="download-link" @click.prevent="downloadUpload(filePath)">
                      <el-icon><Download /></el-icon>
                    </a>
                  </div>
                </div>
              </div>
            </div>
            <div v-if="msg.sources && msg.sources.length > 0" class="sources-section">
              <div class="sources-title">【参考资料引用】</div>
              <div class="sources-list">
                <div v-for="(source, idx) in msg.sources" :key="idx" class="source-item">
                  <span class="source-tag" :class="source.type === '判例' ? 'case-tag' : 'knowledge-tag'">
                    {{ source.type === '判例' ? '判例' : '法律知识' }}
                  </span>
                  <span class="source-info">
                    <template v-if="source.type === '判例'">
                      案号：{{ source.case_number }}，标题：{{ source.title }}
                    </template>
                    <template v-else>
                      {{ source.title }}
                    </template>
                  </span>
                </div>
              </div>
            </div>
            <span class="message-time">{{ msg.create_time }}</span>
          </div>
        </div>

        <div v-if="isLoading" class="loading-item">
          <div class="avatar">
            <el-icon class="ai-avatar-icon"><ChatDotRound /></el-icon>
          </div>
          <div class="message-content">
            <div class="message-bubble loading-bubble">
              <span class="typing-dots">
                <span></span><span></span><span></span>
              </span>
            </div>
          </div>
        </div>
        </div>
      </div>
    </div>

    <div class="chat-input card">
      <div v-if="uploadFiles.length > 0" class="upload-preview">
        <div v-for="(file, idx) in uploadFiles" :key="idx" class="upload-item">
          <div v-if="isImageFile(file)" class="upload-image">
            <img :src="file.preview" :alt="file.name" />
          </div>
          <div v-else class="upload-doc">
            <el-icon class="doc-icon"><Document /></el-icon>
            <span>{{ file.name }}</span>
          </div>
          <el-button type="text" class="remove-btn" @click="removeUpload(idx)">
            <el-icon><Close /></el-icon>
          </el-button>
        </div>
      </div>
      <el-input
        v-model="messageContent"
        type="textarea"
        :rows="3"
        placeholder="输入法律问题..."
        @keyup.enter.exact.prevent="handleSend"
        @keyup.enter.shift.prevent="insertNewLine"
      />
      <div class="input-actions">
        <div class="input-tools">
          <label class="upload-btn">
            <el-icon><Upload /></el-icon>
            <span>上传文件</span>
            <input type="file" multiple accept="image/*,.doc,.docx" @change="handleFileSelect" />
          </label>
          <span class="input-hint">支持图片和Word文档，单个文件不超过10MB</span>
        </div>
        <el-button type="primary" @click="handleSend" :disabled="!messageContent.trim() && uploadFiles.length === 0">
          发送
        </el-button>
      </div>
    </div>

    <el-dialog title="确认清空" v-model="showClearDialog" width="400px">
      <p>确认清空全部AI问答历史记录？删除后数据无法恢复。</p>
      <template #footer>
        <el-button @click="showClearDialog = false">取消</el-button>
        <el-button type="danger" @click="confirmClear">确认清空</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Delete, Message, ChatDotRound, UserFilled, Upload, Document, Download, Close } from '@element-plus/icons-vue'
import { useUserStore } from '@/store/user'
import request, { downloadUpload } from '@/api/request'

const router = useRouter()
const userStore = useUserStore()

const messageList = ref([])
const messageContent = ref('')
const messagesContainer = ref(null)
const isLoading = ref(false)
const showClearDialog = ref(false)
const historySessions = ref([])
const currentSessionId = ref(null)
const currentMessages = ref([])
const uploadFiles = ref([])

let abortController = null

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const quickAsk = (question) => {
  messageContent.value = question
  handleSend()
}

const insertNewLine = () => {
  messageContent.value += '\n'
}

const isImage = (filePath) => {
  const ext = filePath.split('.').pop().toLowerCase()
  return ['png', 'jpg', 'jpeg', 'gif', 'bmp'].includes(ext)
}

const isImageFile = (file) => {
  // 支持两种情况：原始File对象或包装后的fileObj对象
  const fileType = file.file ? file.file.type : file.type
  return fileType && fileType.startsWith('image/')
}

const getFileUrl = (filePath) => {
  return `/uploads/${filePath}`
}

const getFileName = (filePath) => {
  return filePath.split('/').pop()
}

const handleFileSelect = (event) => {
  console.log('handleFileSelect被触发', event)
  const files = event.target.files
  console.log('选择的文件:', files)
  if (!files || files.length === 0) {
    console.log('没有选择文件')
    return
  }

  for (let i = 0; i < files.length; i++) {
    const file = files[i]
    console.log('处理文件:', file.name, file.size, file.type)
    
    if (file.size > 10 * 1024 * 1024) {
      ElMessage.error(`${file.name} 超过10MB限制`)
      continue
    }

    const ext = file.name.split('.').pop().toLowerCase()
    if (!['png', 'jpg', 'jpeg', 'gif', 'bmp', 'doc', 'docx'].includes(ext)) {
      ElMessage.error(`${file.name} 格式不支持，仅支持图片和Word文档`)
      continue
    }

    const fileObj = {
      file: file,
      name: file.name,
      size: file.size
    }

    if (isImageFile(file)) {
      fileObj.preview = URL.createObjectURL(file)
      console.log('创建图片预览:', fileObj.preview)
    }

    uploadFiles.value.push(fileObj)
    console.log('添加到uploadFiles:', uploadFiles.value.length)
  }

  event.target.value = ''
  console.log('uploadFiles最终值:', uploadFiles.value)
}

const removeUpload = (index) => {
  const file = uploadFiles.value[index]
  if (file.preview) {
    URL.revokeObjectURL(file.preview)
  }
  uploadFiles.value.splice(index, 1)
}

const loadHistorySessions = async () => {
  try {
    const data = await request.get('/ai/chat/history', {
      params: {
        page: 1,
        page_size: 100
      }
    })
    const records = data.list || []
    
    const sessions = {}
    let currentSession = null
    
    records.forEach(record => {
      if (record.role === 'user') {
        currentSession = record.id
        sessions[record.id] = {
          id: record.id,
          preview: record.content.substring(0, 30) + (record.content.length > 30 ? '...' : ''),
          time: record.create_time,
          userId: record.user_id,
          user_account: record.user_account
        }
      }
    })
    
    historySessions.value = Object.values(sessions).reverse()
    
    if (historySessions.value.length > 0) {
      loadSession(historySessions.value[0])
    }
  } catch (e) {
    console.error('加载历史会话失败', e)
  }
}

const loadSession = async (session) => {
  currentSessionId.value = session.id
  
  try {
    const data = await request.get('/ai/chat/history', {
      params: {
        page: 1,
        page_size: 100
      }
    })
    
    const records = data.list || []
    const sessionRecords = []
    
    let sessionStarted = false
    let prevUserId = null
    
    for (let i = 0; i < records.length; i++) {
      const record = records[i]
      
      if (record.role === 'user') {
        if (prevUserId !== null && prevUserId !== record.user_id) {
          sessionStarted = false
        }
        
        if (record.id === session.id) {
          sessionStarted = true
        }
        prevUserId = record.user_id
      }
      
      if (sessionStarted) {
        sessionRecords.push(record)
        
        if (record.role === 'ai') {
          const nextRecord = records[i + 1]
          if (!nextRecord || nextRecord.role !== 'user') {
            break
          }
        }
      }
    }
    
    if (sessionRecords.length === 0) {
      sessionRecords.push({
        id: session.id,
        role: 'user',
        content: session.preview.replace('...', ''),
        create_time: session.time,
        user_account: session.user_account
      })
      sessionRecords.push({
        id: session.id + 1000,
        role: 'ai',
        content: 'AI未生成回复',
        create_time: session.time
      })
    }
    
    messageList.value = sessionRecords
    scrollToBottom()
  } catch (e) {
    console.error('加载会话失败', e)
  }
}

const handleSend = async () => {
  if ((!messageContent.value.trim() && uploadFiles.value.length === 0) || isLoading.value) return

  const content = messageContent.value.trim()
  messageContent.value = ''
  
  const userMsg = {
    id: Date.now(),
    role: 'user',
    content: content,
    create_time: new Date().toLocaleString('zh-CN'),
    file_paths: []
  }
  
  messageList.value.push(userMsg)
  scrollToBottom()
  
  isLoading.value = true
  
  if (abortController) {
    abortController.abort()
  }
  
  const historyMessages = messageList.value.slice(0, -1).map(msg => ({
    role: msg.role,
    content: msg.content
  }))
  
  const token = userStore.token
  abortController = new AbortController()
  
  let aiContent = ''
  let aiMsgId = null
  let renderBuffer = ''
  
  try {
    let response
    
    if (uploadFiles.value.length > 0) {
      const formData = new FormData()
      formData.append('messages', JSON.stringify(historyMessages))
      formData.append('new_query', content)
      
      uploadFiles.value.forEach(item => {
        formData.append('files', item.file, item.name)
      })
      
      response = await fetch('/api/ai/stream-chat', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        },
        body: formData,
        signal: abortController.signal
      })
    } else {
      const body = {
        messages: historyMessages,
        new_query: content
      }
      
      response = await fetch('/api/ai/stream-chat', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(body),
        signal: abortController.signal
      })
    }
    
    if (!response.ok) {
      const errorData = await response.json()
      ElMessage.error(errorData.msg || '请求失败')
      isLoading.value = false
      return
    }
    
    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''
    
    while (true) {
      const { done, value } = await reader.read()
      
      if (done) {
        break
      }
      
      buffer += decoder.decode(value, { stream: true })
      
      while (buffer.includes('\n\n')) {
        const [line, rest] = buffer.split('\n\n', 2)
        buffer = rest
        
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.substring(6))
            
            if (data.status === 'error') {
              ElMessage.error(data.content)
              isLoading.value = false
              return
            }
            
            if (data.status === 'completed') {
              if (renderBuffer) {
                aiContent += renderBuffer
                updateAiMessage()
              }
              cleanAiMessage()
              if (data.sources && data.sources.length > 0) {
                const aiMsg = messageList.value.find(m => m.id === aiMsgId)
                if (aiMsg) {
                  aiMsg.sources = data.sources
                }
              }
              if (data.file_paths && data.file_paths.length > 0) {
                const userMsgItem = messageList.value.find(m => m.id === userMsg.id)
                if (userMsgItem) {
                  userMsgItem.file_paths = data.file_paths
                }
              }
              isLoading.value = false
              uploadFiles.value.forEach(item => {
                if (item.preview) {
                  URL.revokeObjectURL(item.preview)
                }
              })
              uploadFiles.value = []
              scrollToBottom()
              return
            }
            
            let content = data.content || ''
            content = content.replace(/[^\u4e00-\u9fa5a-zA-Z0-9。！？；：、，（）《》""''\s]/g, '')
            content = content.replace(/[。！？；：、，]{2,}/g, content => content[0])
            
            if (!content) continue
            
            aiContent += content
            renderBuffer += content
            
            const hasPunctuation = /[。！？；：、\n]/.test(renderBuffer)
            const isLongEnough = renderBuffer.length >= 10
            
            if (hasPunctuation || isLongEnough) {
              let renderContent = renderBuffer
              
              const lastPunctuationIndex = Math.max(
                renderContent.lastIndexOf('。'),
                renderContent.lastIndexOf('！'),
                renderContent.lastIndexOf('？'),
                renderContent.lastIndexOf('；'),
                renderContent.lastIndexOf('：'),
                renderContent.lastIndexOf('、'),
                renderContent.lastIndexOf('\n')
              )
              
              if (lastPunctuationIndex !== -1) {
                renderContent = renderContent.substring(0, lastPunctuationIndex + 1)
                renderBuffer = renderBuffer.substring(lastPunctuationIndex + 1)
              } else {
                renderBuffer = ''
              }
              
              updateAiMessage()
              scrollToBottom()
            }
          } catch (e) {
            console.error('SSE parse error', e)
          }
        }
      }
    }
  } catch (e) {
    if (e.name !== 'AbortError') {
      console.error('Stream chat error', e)
      isLoading.value = false
      ElMessage.error('网络连接异常，请重试')
    }
  } finally {
    abortController = null
  }
  
  function updateAiMessage() {
    if (!aiMsgId) {
      aiMsgId = Date.now() + 1
      const aiMsg = {
        id: aiMsgId,
        role: 'ai',
        content: aiContent,
        create_time: new Date().toLocaleString('zh-CN')
      }
      messageList.value.push(aiMsg)
    } else {
      const aiMsg = messageList.value.find(m => m.id === aiMsgId)
      if (aiMsg) {
        aiMsg.content = aiContent
      }
    }
  }
  
  function cleanAiMessage() {
    if (aiMsgId) {
      const aiMsg = messageList.value.find(m => m.id === aiMsgId)
      if (aiMsg) {
        aiMsg.content = aiMsg.content.replace(/\n{3,}/g, '\n\n')
        aiMsg.content = aiMsg.content.replace(/\s+/g, ' ')
      }
    }
  }
}

const handleClear = () => {
  showClearDialog.value = true
}

const confirmClear = async () => {
  try {
    await request.delete('/ai/chat/clear')
    messageList.value = []
    historySessions.value = []
    currentSessionId.value = null
    showClearDialog.value = false
    ElMessage.success('清空成功')
  } catch (e) {
    ElMessage.error('清空失败')
  }
}

onMounted(() => {
  if (!userStore.token) {
    router.push('/login')
    return
  }
  
  loadHistorySessions()
})

onUnmounted(() => {
  if (abortController) {
    abortController.abort()
  }
})
</script>

<script>
export default {
  name: 'AiChat'
}
</script>

<style scoped>
.ai-chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 120px);
  gap: 16px;
}

.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
}

.header-left {
  flex: 1;
}

.title-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.title-line {
  width: 4px;
  height: 24px;
  background: #165DFF;
  border-radius: 2px;
}

.title-content {
  display: flex;
  flex-direction: column;
}

.main-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.sub-title {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.header-right {
  display: flex;
  gap: 12px;
}

.chat-body {
  flex: 1;
  display: flex;
  gap: 16px;
  overflow: hidden;
}

.chat-sidebar {
  width: 280px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sidebar-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  padding: 16px 20px;
  margin: 0;
  border-bottom: 1px solid #f0f0f0;
}

.empty-session {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #909399;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

.session-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.session-item {
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 4px;
}

.session-item:hover {
  background: #f5f7fa;
}

.session-item.active {
  background: #e6f0ff;
}

.session-user {
  font-size: 11px;
  color: #165DFF;
  margin-bottom: 4px;
}

.session-preview {
  font-size: 13px;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.session-time {
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}

.empty-messages {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #909399;
}

.ai-icon {
  font-size: 80px;
  color: #165DFF;
  margin-bottom: 16px;
}

.empty-messages h3 {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 8px 0;
}

.empty-messages p {
  font-size: 14px;
  margin: 0 0 24px 0;
}

.quick-questions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
}

.message-item {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message-item.user {
  flex-direction: row-reverse;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: #f5f7fa;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.ai-avatar-icon {
  color: #165DFF;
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
  line-height: 1.6;
}

.message-item.user .message-bubble {
  background: #165DFF;
  color: #ffffff;
}

.user-account-tag {
  display: block;
  font-size: 11px;
  color: rgba(255, 255, 255, 0.8);
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed rgba(255, 255, 255, 0.3);
}

.uploaded-files {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.file-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.image-preview {
  max-width: 200px;
  max-height: 200px;
  border-radius: 4px;
  overflow: hidden;
}

.image-preview img {
  width: 100%;
  height: auto;
  display: block;
}

.doc-preview {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 4px;
  font-size: 12px;
}

.doc-icon {
  color: #606266;
}

.message-item.user .doc-icon {
  color: rgba(255, 255, 255, 0.8);
}

.message-item.user .doc-preview {
  background: rgba(255, 255, 255, 0.15);
}

.download-link {
  color: #165DFF;
}

.message-item.user .download-link {
  color: #ffffff;
}

.loading-bubble {
  display: flex;
  align-items: center;
}

.typing-dots {
  display: flex;
  gap: 4px;
}

.typing-dots span {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #909399;
  animation: typing 1.4s infinite ease-in-out both;
}

.typing-dots span:nth-child(1) { animation-delay: -0.32s; }
.typing-dots span:nth-child(2) { animation-delay: -0.16s; }

@keyframes typing {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.message-time {
  display: block;
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.message-item.user .message-time {
  text-align: right;
}

.sources-section {
  margin-top: 8px;
  padding: 8px 12px;
  background: #f8fafc;
  border-radius: 6px;
  border-left: 3px solid #165DFF;
}

.sources-title {
  font-size: 12px;
  font-weight: 600;
  color: #165DFF;
  margin-bottom: 6px;
}

.sources-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.source-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #606266;
}

.source-tag {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 4px;
  font-weight: 500;
}

.case-tag {
  background: #dbeafe;
  color: #165DFF;
}

.knowledge-tag {
  background: #dcfce7;
  color: #22c55e;
}

.source-info {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-input {
  padding: 16px;
}

.upload-preview {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.upload-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  background: #f5f7fa;
  border-radius: 4px;
}

.upload-image {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  overflow: hidden;
}

.upload-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.upload-doc {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #606266;
}

.remove-btn {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 18px;
  height: 18px;
  padding: 0;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 12px;
}

.input-tools {
  display: flex;
  align-items: center;
  gap: 12px;
}

.upload-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  background: #f5f7fa;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  color: #606266;
  transition: all 0.3s;
}

.upload-btn:hover {
  background: #e6f0ff;
  color: #165DFF;
}

.upload-btn input {
  display: none;
}

.input-hint {
  font-size: 12px;
  color: #909399;
}

.card {
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}
</style>