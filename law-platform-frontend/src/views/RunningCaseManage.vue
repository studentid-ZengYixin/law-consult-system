<template>
  <div class="running-case-container">
    <div class="page-header card">
      <div class="header-left">
        <h2>在办案件管理</h2>
        <p class="page-desc">快速管理已承接的委托案件，实时跟进案件进度</p>
      </div>
      <div class="header-right">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索案件名称或客户姓名"
          clearable
          style="width: 240px; margin-right: 12px;"
          @clear="fetchCaseList"
          @keyup.enter="fetchCaseList"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-button type="primary" @click="fetchCaseList">
          <el-icon style="margin-right: 4px;"><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="case-list" v-loading="loading">
      <template v-if="loading">
        <div v-for="i in 3" :key="i" class="case-card card skeleton-card">
          <el-skeleton :rows="5" animated />
        </div>
      </template>

      <el-empty v-else-if="caseList.length === 0" description="暂无在办案件" />

      <div
        v-else
        v-for="item in caseList"
        :key="item.id"
        class="case-card card"
      >
        <div class="card-header">
          <h3 class="case-title" @click="handleViewDetail(item)">{{ item.title }}</h3>
          <div class="header-right">
            <el-tag type="primary" effect="light">进行中</el-tag>
            <span class="create-time">签约时间：{{ item.create_time }}</span>
          </div>
        </div>

        <div class="card-body">
          <div class="client-info">
            <div class="info-item">
              <span class="info-label">客户姓名</span>
              <span class="info-value">{{ item.user_info?.username || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">委托金额</span>
              <span class="info-value amount">¥{{ item.amount || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="info-label">案件进度</span>
              <el-progress
                :percentage="item.progress || 0"
                :stroke-width="8"
                style="width: 160px;"
              />
            </div>
          </div>

          <div class="latest-message" v-if="item.latest_message">
            <div class="message-label">
              <el-icon style="margin-right: 4px;"><ChatDotRound /></el-icon>
              最新沟通留言
            </div>
            <div class="message-content">{{ item.latest_message }}</div>
          </div>
        </div>

        <div class="card-footer">
          <el-button type="primary" plain @click="handleSendMessage(item)">
            <el-icon style="margin-right: 4px;"><Message /></el-icon>
            发送消息
          </el-button>
          <el-button @click="handleViewChatHistory(item)">
            <el-icon style="margin-right: 4px;"><ChatLineSquare /></el-icon>
            聊天记录
          </el-button>
          <el-button type="primary" @click="handleViewDetail(item)">
            查看详情
            <el-icon style="margin-left: 4px;"><ArrowRight /></el-icon>
          </el-button>
        </div>
      </div>
    </div>

    <el-dialog v-model="detailDialogVisible" title="案件详情" width="800px" top="5vh">
      <div class="detail-content" v-if="currentDetail" v-loading="detailLoading">
        <div class="detail-header">
          <h2 class="detail-title">{{ currentDetail.title }}</h2>
          <el-tag type="primary" effect="light" size="large">进行中</el-tag>
        </div>

        <div class="detail-section">
          <h4 class="section-title">双方信息</h4>
          <div class="parties-detail">
            <div class="party-card">
              <el-avatar :size="48" :src="currentDetail.user_info?.avatar">
                <el-icon :size="24"><UserFilled /></el-icon>
              </el-avatar>
              <div class="party-info">
                <span class="party-name">{{ currentDetail.user_info?.username }}</span>
                <el-tag size="small" type="success">委托方</el-tag>
              </div>
            </div>
            <span class="arrow">→</span>
            <div class="party-card">
              <el-avatar :size="48" :src="currentDetail.lawyer_info?.avatar">
                <el-icon :size="24"><UserFilled /></el-icon>
              </el-avatar>
              <div class="party-info">
                <span class="party-name">{{ currentDetail.lawyer_info?.real_name }}</span>
                <el-tag size="small">{{ currentDetail.lawyer_info?.practice_field }}</el-tag>
              </div>
            </div>
          </div>
        </div>

        <div class="detail-section">
          <h4 class="section-title">案件信息</h4>
          <div class="info-grid">
            <div class="info-item">
              <span class="label">委托金额</span>
              <span class="value amount">¥{{ currentDetail.amount || '0.00' }}</span>
            </div>
            <div class="info-item">
              <span class="label">创建时间</span>
              <span class="value">{{ currentDetail.create_time }}</span>
            </div>
            <div class="info-item">
              <span class="label">更新时间</span>
              <span class="value">{{ currentDetail.update_time || '-' }}</span>
            </div>
          </div>
          <div class="description-block">
            <span class="label">案件描述</span>
            <p class="description-text">{{ currentDetail.description || '暂无案件描述' }}</p>
          </div>
        </div>

        <div class="detail-section">
          <h4 class="section-title">合同文件</h4>
          <div v-if="currentDetail.contract_file" class="file-info">
            <el-icon><Document /></el-icon>
            <span class="file-name">{{ getFileName(currentDetail.contract_file) }}</span>
            <el-button type="primary" link @click="handleDownload(currentDetail.contract_file)">
              下载
            </el-button>
          </div>
          <div v-else class="no-file">暂未上传合同文件</div>
        </div>
      </div>

      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Search,
  Refresh,
  ChatDotRound,
  Message,
  ChatLineSquare,
  ArrowRight,
  UserFilled,
  Document
} from '@element-plus/icons-vue'
import request, { downloadUpload } from '@/api/request'

const router = useRouter()
const loading = ref(false)
const searchKeyword = ref('')
const caseList = ref([])

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

const fetchCaseList = async () => {
  loading.value = true
  try {
    const data = await request.get('/contract/list', {
      params: {
        status: 'processing',
        keyword: searchKeyword.value
      }
    })
    caseList.value = data?.list || data || []
  } catch (e) {
    ElMessage.error('案件列表加载失败')
  } finally {
    loading.value = false
  }
}

const handleViewDetail = async (item) => {
  detailDialogVisible.value = true
  detailLoading.value = true
  currentDetail.value = null
  try {
    currentDetail.value = await request.get(`/contract/detail/${item.id}`)
  } catch (e) {
    ElMessage.error('获取详情失败')
    detailDialogVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

const findSessionWithUser = async (userId) => {
  try {
    const data = await request.get('/consult/session/list', {
      params: { page: 1, page_size: 100 }
    })
    const sessionList = data?.list || []
    const session = sessionList.find(s => s.other_user?.user_id === userId)
    return session
  } catch (e) {
    return null
  }
}

const handleSendMessage = async (item) => {
  const userId = item.user_id || item.user_info?.user_id
  if (!userId) {
    ElMessage.warning('未找到用户信息')
    return
  }
  const session = await findSessionWithUser(userId)
  if (session) {
    router.push(`/consult/${session.session_id}`)
  } else {
    ElMessage.info('暂未找到与该客户的咨询会话，请先前往咨询管理创建会话')
    router.push('/consult')
  }
}

const handleViewChatHistory = async (item) => {
  const userId = item.user_id || item.user_info?.user_id
  if (!userId) {
    ElMessage.warning('未找到用户信息')
    return
  }
  const session = await findSessionWithUser(userId)
  if (session) {
    router.push(`/consult/${session.session_id}`)
  } else {
    ElMessage.info('暂无与该客户的聊天记录')
    router.push('/consult')
  }
}

const getFileName = (filePath) => {
  if (!filePath) return ''
  const parts = filePath.split('/')
  return parts[parts.length - 1]
}

const handleDownload = (filePath) => {
  if (!filePath) return
  downloadUpload(filePath)
}

onMounted(() => {
  fetchCaseList()
})
</script>

<style scoped>
.running-case-container {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0 0 8px 0;
  font-size: 22px;
  color: #303133;
}

.page-desc {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.case-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.case-card {
  padding: 20px 24px;
  transition: all 0.3s;
}

.case-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.case-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  cursor: pointer;
  transition: color 0.3s;
}

.case-title:hover {
  color: #165DFF;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.create-time {
  font-size: 13px;
  color: #909399;
}

.card-body {
  margin-bottom: 16px;
}

.client-info {
  display: flex;
  gap: 40px;
  margin-bottom: 16px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.info-label {
  font-size: 13px;
  color: #909399;
}

.info-value {
  font-size: 15px;
  color: #303133;
  font-weight: 500;
}

.info-value.amount {
  color: #e6a23c;
  font-size: 18px;
}

.latest-message {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 12px 16px;
}

.message-label {
  display: flex;
  align-items: center;
  font-size: 13px;
  color: #606266;
  margin-bottom: 8px;
  font-weight: 500;
}

.message-content {
  font-size: 14px;
  color: #303133;
  line-height: 1.6;
}

.card-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}

.skeleton-card {
  padding: 24px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}

.detail-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.detail-section {
  margin-bottom: 24px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #165DFF;
  margin: 0 0 12px 0;
  padding-left: 12px;
  border-left: 3px solid #165DFF;
}

.parties-detail {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 32px;
}

.party-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  transition: all 0.2s;
}

.party-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.party-info .party-name {
  font-size: 14px;
  font-weight: 500;
}

.arrow {
  font-size: 20px;
  color: #c0c4cc;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.info-grid .info-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.info-grid .info-item .label {
  font-size: 12px;
  color: #909399;
}

.info-grid .info-item .value {
  font-size: 14px;
  color: #303133;
}

.info-grid .info-item .value.amount {
  font-size: 18px;
  font-weight: 600;
  color: #e6a23c;
}

.description-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.description-block .label {
  font-size: 12px;
  color: #909399;
}

.description-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin: 0;
  white-space: pre-wrap;
}

.file-info {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.file-name {
  flex: 1;
  font-size: 14px;
  color: #303133;
}

.no-file {
  font-size: 14px;
  color: #909399;
  text-align: center;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
}
</style>
