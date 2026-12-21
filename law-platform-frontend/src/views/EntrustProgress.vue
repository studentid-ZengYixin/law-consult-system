<template>
  <div class="progress-container">
    <!-- 页面标题 -->
    <div class="page-header card">
      <div class="header-left">
        <h2 class="page-title">委托进展提醒</h2>
        <p class="page-subtitle">查看您的委托案件最新状态变更通知</p>
      </div>
      <div class="header-right">
        <div class="stat-mini">
          <span class="stat-mini-label">最新进展</span>
          <span class="stat-mini-value">{{ total }}</span>
        </div>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar card">
      <div class="filter-left">
        <el-radio-group v-model="filterStatus" @change="handleFilterChange">
          <el-radio-button label="all">全部进展</el-radio-button>
          <el-radio-button label="accepted">已接受</el-radio-button>
          <el-radio-button label="processing">办理中</el-radio-button>
          <el-radio-button label="completed">已完成</el-radio-button>
          <el-radio-button label="canceled">已取消</el-radio-button>
        </el-radio-group>
      </div>
      <div class="filter-right">
        <el-button @click="goToContract">
          <el-icon style="margin-right: 4px;"><List /></el-icon>
          查看全部委托
        </el-button>
      </div>
    </div>

    <!-- 进展列表 -->
    <div class="progress-list" v-loading="loading">
      <!-- 骨架屏 -->
      <template v-if="loading">
        <div v-for="i in 4" :key="i" class="progress-item card skeleton-item">
          <el-skeleton :rows="3" animated />
        </div>
      </template>

      <!-- 空状态 -->
      <el-empty v-else-if="progressList.length === 0" description="暂无委托进展通知" />

      <!-- 进展项 -->
      <div
        v-else
        v-for="item in progressList"
        :key="item.id"
        class="progress-item card"
        @click="handleShowDetail(item)"
      >
        <!-- 左侧状态图标 -->
        <div class="progress-icon" :class="getStatusIconClass(item.status)">
          <el-icon :size="24">
            <component :is="getStatusIcon(item.status)" />
          </el-icon>
        </div>

        <!-- 中间内容 -->
        <div class="progress-content">
          <div class="progress-title">
            <span class="title-text">{{ item.title }}</span>
            <el-tag :style="getStatusStyle(item.status)" size="small">
              {{ getStatusText(item.status) }}
            </el-tag>
          </div>
          <div class="progress-desc">
            <span class="progress-message">{{ getProgressMessage(item.status) }}</span>
          </div>
          <div class="progress-meta">
            <span class="lawyer-name">
              <el-icon :size="12"><User /></el-icon>
              {{ item.lawyer_info?.real_name || '未知律师' }}
            </span>
            <span class="update-time">
              <el-icon :size="12"><Clock /></el-icon>
              {{ item.update_time || item.create_time }}
            </span>
          </div>
        </div>

        <!-- 右侧箭头 -->
        <div class="progress-arrow">
          <el-icon :size="20" color="#c0c4cc"><ArrowRight /></el-icon>
        </div>
      </div>
    </div>

    <!-- 分页 -->
    <div class="pagination-wrapper" v-if="total > 0">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handlePageChange"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 委托详情弹窗（复用Contract的样式） -->
    <el-dialog v-model="detailDialogVisible" title="委托详情" width="800px" top="5vh">
      <div class="detail-content" v-if="currentDetail" v-loading="detailLoading">
        <!-- 标题 + 状态 -->
        <div class="detail-header">
          <h2 class="detail-title">{{ currentDetail.title }}</h2>
          <el-tag :style="getStatusStyle(currentDetail.status)" size="large">
            {{ getStatusText(currentDetail.status) }}
          </el-tag>
        </div>

        <!-- 双方信息 -->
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

        <!-- 合同文件 -->
        <div class="detail-section contract-section">
          <div class="section-header">
            <h4 class="section-title contract-title">
              <el-icon style="margin-right: 6px;"><Document /></el-icon>
              合同文件
            </h4>
            <el-tag v-if="currentDetail.contract_file" type="success" effect="light" size="small">已签署</el-tag>
            <el-tag v-else type="warning" effect="light" size="small">待签署</el-tag>
          </div>
          <div v-if="currentDetail.contract_file" class="contract-file-card">
            <div class="contract-icon">
              <el-icon :size="36" color="#165DFF"><Document /></el-icon>
            </div>
            <div class="contract-info">
              <span class="contract-name">{{ getFileName(currentDetail.contract_file) }}</span>
              <span class="contract-desc">委托服务合同文件</span>
            </div>
            <el-button type="primary" @click="handleDownload(currentDetail.contract_file)">
              <el-icon style="margin-right: 4px;"><Download /></el-icon>
              下载合同
            </el-button>
          </div>
          <div v-else class="contract-empty">
            <el-icon :size="32" color="#c0c4cc"><Document /></el-icon>
            <span class="empty-text">暂未上传合同文件</span>
          </div>
        </div>

        <!-- 案件信息 -->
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
  User,
  Clock,
  ArrowRight,
  Check,
  Close,
  Loading,
  Finished,
  List,
  UserFilled,
  Document,
  Download
} from '@element-plus/icons-vue'
import request, { downloadUpload } from '@/api/request'

const router = useRouter()

// ========== 状态 ==========
const filterStatus = ref('all')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const progressList = ref([])
const loading = ref(false)

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

// ========== 状态映射 ==========
const statusMap = {
  pending: { text: '待确认', bg: '#ecf2ff', color: '#165DFF' },
  accepted: { text: '已接受', bg: '#165DFF', color: '#ffffff' },
  processing: { text: '办理中', bg: '#0e42d2', color: '#ffffff' },
  completed: { text: '已完成', bg: '#e8f7ee', color: '#00b42a' },
  canceled: { text: '已取消', bg: '#f2f3f5', color: '#909399' }
}

const getStatusText = (status) => statusMap[status]?.text || status
const getStatusStyle = (status) => {
  const s = statusMap[status]
  return {
    background: s?.bg,
    color: s?.color,
    border: 'none'
  }
}

// ========== 图标映射 ==========
const getStatusIcon = (status) => {
  const iconMap = {
    accepted: Check,
    processing: Loading,
    completed: Finished,
    canceled: Close
  }
  return iconMap[status] || Check
}

const getStatusIconClass = (status) => {
  const classMap = {
    accepted: 'icon-accepted',
    processing: 'icon-processing',
    completed: 'icon-completed',
    canceled: 'icon-canceled'
  }
  return classMap[status] || 'icon-default'
}

// ========== 进展消息 ==========
const getProgressMessage = (status) => {
  const msgMap = {
    accepted: '律师已接受您的委托，请等待合同签署',
    processing: '律师已开始办理您的委托案件',
    completed: '您的委托案件已办理完成',
    canceled: '律师已拒绝了您的委托申请'
  }
  return msgMap[status] || '委托状态已更新'
}

// ========== 方法 ==========

/**
 * 获取进展列表
 */
const fetchProgressList = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value,
      role_view: 'my_entrust',
      sort_by: 'update_time',
      sort_order: 'desc'
    }

    if (filterStatus.value === 'all') {
      params.status_in = 'accepted,processing,completed,canceled'
    } else {
      params.status = filterStatus.value
    }

    const data = await request.get('/contract/list', { params })
    progressList.value = data.list || []
    total.value = data.total || 0
  } catch (e) {
    console.error('获取委托进展失败', e)
    progressList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/**
 * 筛选切换
 */
const handleFilterChange = () => {
  page.value = 1
  fetchProgressList()
}

/**
 * 分页变化
 */
const handlePageChange = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
  fetchProgressList()
}

/**
 * 查看详情
 */
const handleShowDetail = async (item) => {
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

/**
 * 跳转合同页面
 */
const goToContract = () => {
  router.push('/contract')
}

/**
 * 下载合同
 */
const handleDownload = (filePath) => {
  if (!filePath) return
  downloadUpload(filePath)
}

/**
 * 获取文件名
 */
const getFileName = (filePath) => {
  if (!filePath) return ''
  return filePath.split('/').pop() || filePath
}

/**
 * 标记所有进展为已读
 */
const markAllRead = async () => {
  try {
    await request.put('/contract/mark-progress-read')
  } catch (e) {
    console.error('标记已读失败', e)
  }
}

// ========== 生命周期 ==========
onMounted(() => {
  fetchProgressList()
  markAllRead()
})
</script>

<style scoped>
.progress-container {
  padding: 0;
}

/* 页面头部 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px 28px;
  margin-bottom: 20px;
  background: linear-gradient(135deg, #ffffff 0%, #f0f5ff 100%);
  border-left: 4px solid #165DFF;
}

.header-left {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.page-title {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.page-subtitle {
  font-size: 13px;
  color: #909399;
  margin: 0;
}

.stat-mini {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 10px 20px;
  background: rgba(22, 93, 255, 0.06);
  border-radius: 8px;
}

.stat-mini-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.stat-mini-value {
  font-size: 20px;
  font-weight: 600;
  color: #165DFF;
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  margin-bottom: 20px;
}

/* 进展列表 */
.progress-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.progress-item {
  display: flex;
  align-items: center;
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
}

.progress-item:hover {
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.1);
  transform: translateX(4px);
}

.skeleton-item {
  min-height: 100px;
}

/* 左侧图标 */
.progress-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
  flex-shrink: 0;
  color: #ffffff;
}

.progress-icon.icon-accepted {
  background: linear-gradient(135deg, #165DFF 0%, #3b82f6 100%);
}

.progress-icon.icon-processing {
  background: linear-gradient(135deg, #0e42d2 0%, #165DFF 100%);
}

.progress-icon.icon-completed {
  background: linear-gradient(135deg, #00b42a 0%, #23c343 100%);
}

.progress-icon.icon-canceled {
  background: linear-gradient(135deg, #909399 0%, #c0c4cc 100%);
}

.progress-icon.icon-default {
  background: linear-gradient(135deg, #165DFF 0%, #3b82f6 100%);
}

/* 中间内容 */
.progress-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.progress-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.title-text {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.progress-desc {
  font-size: 14px;
  color: #606266;
}

.progress-message {
  display: inline-block;
}

.progress-meta {
  display: flex;
  align-items: center;
  gap: 20px;
  font-size: 12px;
  color: #909399;
}

.lawyer-name,
.update-time {
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 右侧箭头 */
.progress-arrow {
  margin-left: 16px;
  flex-shrink: 0;
}

/* 分页 */
.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}

/* 详情弹窗 */
.detail-content {
  max-height: 70vh;
  overflow-y: auto;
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

/* 合同区块 */
.contract-section {
  background: linear-gradient(135deg, #f0f5ff 0%, #e6f0ff 100%);
  border: 1px solid #c9d8ff;
  border-radius: 10px;
  padding: 18px 20px;
  margin-bottom: 24px;
}

.contract-section .section-header {
  display: flex;
  align-items: center;
  margin-bottom: 14px;
}

.contract-section .section-title {
  margin: 0;
  padding-left: 0;
  border-left: none;
  font-size: 15px;
  flex: 1;
}

.contract-file-card {
  display: flex;
  align-items: center;
  gap: 16px;
  background: #ffffff;
  border-radius: 8px;
  padding: 16px 20px;
  box-shadow: 0 2px 8px rgba(22, 93, 255, 0.08);
}

.contract-icon {
  width: 56px;
  height: 56px;
  background: #e6f0ff;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.contract-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.contract-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.contract-desc {
  font-size: 12px;
  color: #909399;
}

.contract-empty {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #ffffff;
  border-radius: 8px;
  padding: 18px 20px;
  border: 1px dashed #c0c4cc;
}

.contract-empty .empty-text {
  flex: 1;
  font-size: 14px;
  color: #909399;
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
  color: #909399;
  font-size: 16px;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.info-item .label {
  font-size: 12px;
  color: #909399;
}

.info-item .value {
  font-size: 14px;
  color: #303133;
}

.info-item .value.amount {
  font-size: 18px;
  font-weight: 600;
  color: #165DFF;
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
</style>
