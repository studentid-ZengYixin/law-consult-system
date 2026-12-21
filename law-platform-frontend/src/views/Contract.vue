<template>
    <div class="contract-container">
      <!-- 页面标题 -->
      <div class="page-header card">
        <div class="header-left">
          <h2 class="page-title">{{ userStore.isUser ? '我的案件与合同' : '案件委托与合同管理' }}</h2>
          <p class="page-subtitle">{{ userStore.isUser ? '查看我的委托案件与合同信息' : '委托案件全流程跟踪，合同文件一站式管理' }}</p>
        </div>
        <div class="header-right">
          <div class="stat-mini">
            <span class="stat-mini-label">全部委托</span>
            <span class="stat-mini-value">{{ total }}</span>
          </div>
        </div>
      </div>

      <!-- 顶部筛选栏 -->
      <div class="filter-bar card">
        <div class="filter-left">
          <el-tabs v-model="activeStatus" @tab-change="handleStatusChange">
            <el-tab-pane label="全部" name="all" />
            <el-tab-pane label="待确认" name="pending" />
            <el-tab-pane label="已接受" name="accepted" />
            <el-tab-pane label="办理中" name="processing" />
            <el-tab-pane label="已完成" name="completed" />
            <el-tab-pane label="已取消" name="canceled" />
          </el-tabs>
        </div>
        <div class="filter-right">
          <span v-if="!userStore.isAdmin" class="view-tip">
            {{ userStore.isUser ? '我发起的委托' : '我受托的委托' }}
          </span>
          <el-select v-else v-model="roleView" placeholder="委托视角" @change="handleRoleViewChange">
            <el-option label="全部委托" value="all" />
            <el-option label="用户视角" value="my_entrust" />
            <el-option label="律师视角" value="my_accept" />
          </el-select>
          <el-button v-if="userStore.isUser" type="primary" @click="handleCreateEntrust">发起新委托</el-button>
        </div>
      </div>

      <!-- 委托列表 -->
      <div class="contract-list" v-loading="loading">
        <!-- 骨架屏 -->
        <template v-if="loading">
          <div v-for="i in 4" :key="i" class="contract-card card skeleton-card">
            <el-skeleton :rows="4" animated />
          </div>
        </template>

        <!-- 空状态 -->
        <el-empty v-else-if="contractList.length === 0" :description="getEmptyText()" />

        <!-- 委托卡片 -->
        <div
          v-else
          v-for="item in contractList"
          :key="item.id"
          class="contract-card card"
        >
          <!-- 第一行：标题 + 状态 -->
          <div class="card-header">
            <div class="header-left">
              <h3 class="contract-title" @click="handleShowDetail(item)">{{ item.title }}</h3>
              <div class="contract-tag" :class="{ 'has-contract': item.contract_file, 'no-contract': !item.contract_file }">
                <el-icon :size="14"><Document /></el-icon>
                <span>{{ item.contract_file ? '已签合同' : '待签合同' }}</span>
              </div>
            </div>
            <div class="header-right">
              <el-tag :style="getStatusStyle(item.status)">{{ getStatusText(item.status) }}</el-tag>
              <span class="create-time">{{ item.create_time }}</span>
            </div>
          </div>

          <!-- 第二行：双方信息 + 金额 -->
          <div class="card-info">
            <div class="parties">
              <div class="party-item">
                <el-avatar :size="32" :src="item.user_info?.avatar">
                  <el-icon :size="16"><UserFilled /></el-icon>
                </el-avatar>
                <span class="party-name">{{ item.user_info?.username }}</span>
                <el-tag size="small" type="success">委托方</el-tag>
              </div>
              <span class="arrow">→</span>
              <div class="party-item">
                <el-avatar :size="32" :src="item.lawyer_info?.avatar">
                  <el-icon :size="16"><UserFilled /></el-icon>
                </el-avatar>
                <span class="party-name">{{ item.lawyer_info?.real_name }}</span>
                <el-tag size="small">律师</el-tag>
              </div>
            </div>
            <div class="amount" v-if="item.amount">
              <span class="amount-value">¥{{ item.amount }}</span>
            </div>
          </div>

          <!-- 第三行：描述 + 操作按钮 -->
          <div class="card-footer">
            <p class="description">{{ item.description || '暂无案件描述' }}</p>
            <div class="actions">
              <!-- 用户角色 + 待确认：可取消 -->
              <template v-if="userStore.isUser && item.status === 'pending'">
                <el-button size="small" @click="handleCancel(item.id)">取消委托</el-button>
              </template>
              <!-- 律师角色 + 待确认：可接受/拒绝 -->
              <template v-if="userStore.isLawyer && item.status === 'pending'">
                <el-button size="small" @click="handleReject(item.id)">拒绝</el-button>
                <el-button type="primary" size="small" @click="handleAccept(item.id)">接受</el-button>
              </template>
              <!-- 律师角色 + 已接受：可上传合同/开始办理 -->
              <template v-if="userStore.isLawyer && item.status === 'accepted'">
                <el-button size="small" @click="handleUploadContract(item)">上传合同</el-button>
                <el-button type="primary" size="small" @click="handleStartProcess(item.id)">开始办理</el-button>
              </template>
              <!-- 律师角色 + 办理中：可标记完成 -->
              <template v-if="userStore.isLawyer && item.status === 'processing'">
                <el-button type="primary" size="small" @click="handleComplete(item.id)">标记完成</el-button>
              </template>
              <!-- 通用：查看详情 -->
              <el-button size="small" @click="handleShowDetail(item)">查看详情</el-button>
            </div>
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

      <!-- 创建委托弹窗 -->
      <el-dialog v-model="createDialogVisible" title="发起案件委托" width="600px">
        <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="100px">
          <el-form-item label="受托律师" prop="lawyer_id">
            <div v-if="prefillLawyer" class="lawyer-prefill">
              <el-avatar :size="32" :src="prefillLawyer.avatar">
                <el-icon :size="16"><UserFilled /></el-icon>
              </el-avatar>
              <span>{{ prefillLawyer.real_name }}</span>
              <el-tag size="small">{{ prefillLawyer.practice_field }}</el-tag>
            </div>
            <el-select
              v-else
              v-model="createForm.lawyer_id"
              placeholder="请选择律师"
              filterable
              @focus="handleSelectLawyer"
            >
              <el-option
                v-for="lawyer in lawyerOptions"
                :key="lawyer.id"
                :label="lawyer.real_name"
                :value="lawyer.user_id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="委托标题" prop="title">
            <el-input v-model="createForm.title" placeholder="请输入委托标题" maxlength="200" show-word-limit />
          </el-form-item>
          <el-form-item label="案件描述" prop="description">
            <el-input
              v-model="createForm.description"
              type="textarea"
              :rows="4"
              placeholder="请详细描述案件情况"
            />
          </el-form-item>
          <el-form-item label="委托金额">
            <el-input-number
              v-model="createForm.amount"
              :precision="2"
              :min="0"
              :max="9999999"
              placeholder="请输入委托金额"
              style="width: 100%"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="createDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmitCreate" :loading="createLoading">提交委托</el-button>
        </template>
      </el-dialog>

      <!-- 委托详情弹窗 -->
      <el-dialog v-model="detailDialogVisible" :title="userStore.isUser ? '我的案件与合同详情' : '案件委托与合同详情'" width="800px" top="5vh">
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
              <div class="party-card" @click="goToUserDetail(currentDetail.user_id)">
                <el-avatar :size="48" :src="currentDetail.user_info?.avatar">
                  <el-icon :size="24"><UserFilled /></el-icon>
                </el-avatar>
                <div class="party-info">
                  <span class="party-name">{{ currentDetail.user_info?.username }}</span>
                  <el-tag size="small" type="success">委托方</el-tag>
                </div>
              </div>
              <span class="arrow">→</span>
              <div class="party-card" @click="goToLawyerDetail(currentDetail.lawyer_id)">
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

          <!-- 合同文件（突出展示） -->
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
              <el-button v-if="userStore.isLawyer && currentDetail.status === 'accepted'" type="primary" size="small" @click="handleUploadContract(currentDetail)">
                上传合同
              </el-button>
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
          <!-- 用户 + 待确认 -->
          <template v-if="userStore.isUser && currentDetail?.status === 'pending'">
            <el-button @click="handleCancel(currentDetail.id)">取消委托</el-button>
          </template>
          <!-- 律师 + 待确认 -->
          <template v-if="userStore.isLawyer && currentDetail?.status === 'pending'">
            <el-button @click="handleReject(currentDetail.id)">拒绝</el-button>
            <el-button type="primary" @click="handleAccept(currentDetail.id)">接受</el-button>
          </template>
          <!-- 律师 + 已接受 -->
          <template v-if="userStore.isLawyer && currentDetail?.status === 'accepted'">
            <el-button @click="handleUploadContract(currentDetail)">上传合同</el-button>
            <el-button type="primary" @click="handleStartProcess(currentDetail.id)">开始办理</el-button>
          </template>
          <!-- 律师 + 办理中 -->
          <template v-if="userStore.isLawyer && currentDetail?.status === 'processing'">
            <el-button type="primary" @click="handleComplete(currentDetail.id)">标记完成</el-button>
          </template>
          <el-button @click="detailDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 上传合同弹窗 -->
      <el-dialog v-model="uploadDialogVisible" title="上传合同文件" width="500px">
        <div class="upload-tip">仅支持 PDF、Word 格式文件，单文件不超过 10MB</div>
        <el-upload
          ref="uploadRef"
          :auto-upload="false"
          :limit="1"
          :accept="'.pdf,.doc,.docx'"
          :before-upload="beforeContractUpload"
          :on-change="handleContractChange"
          :file-list="fileList"
        >
          <el-button>选择文件</el-button>
        </el-upload>
        <template #footer>
          <el-button @click="uploadDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmitUpload" :disabled="!uploadFile" :loading="uploadLoading">
            上传
          </el-button>
        </template>
      </el-dialog>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import request, { downloadUpload } from '@/api/request'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

// ========== 状态 ==========
const activeStatus = ref('all')
const roleView = ref('all')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const contractList = ref([])
const loading = ref(false)

const createDialogVisible = ref(false)
const createLoading = ref(false)
const createFormRef = ref(null)
const createForm = ref({
  lawyer_id: null,
  title: '',
  description: '',
  amount: null
})
const prefillLawyer = ref(null)
const lawyerOptions = ref([])

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

const uploadDialogVisible = ref(false)
const uploadLoading = ref(false)
const uploadRef = ref(null)
const uploadFile = ref(null)
const uploadEntrustId = ref(null)
const fileList = ref([])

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

const getEmptyText = () => {
  const statusText = activeStatus.value === 'all' ? '' : getStatusText(activeStatus.value)
  return `暂无${statusText}的委托`
}

// ========== 方法 ==========

/**
 * 获取委托列表
 */
const fetchContractList = async () => {
  loading.value = true
  try {
    const params = {
      page: page.value,
      page_size: pageSize.value
    }

    if (activeStatus.value !== 'all') {
      params.status = activeStatus.value
    }

    // 角色视角
    if (userStore.isUser) {
      params.role_view = 'my_entrust'
    } else if (userStore.isLawyer) {
      params.role_view = 'my_accept'
    } else if (userStore.isAdmin && roleView.value !== 'all') {
      params.role_view = roleView.value
    }

    const data = await request.get('/contract/list', { params })
    contractList.value = data.list || []
    total.value = data.total || 0
  } catch (e) {
    console.error('获取委托列表失败', e)
    contractList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/**
 * 状态切换
 */
const handleStatusChange = () => {
  page.value = 1
  fetchContractList()
}

/**
 * 角色视角切换
 */
const handleRoleViewChange = () => {
  page.value = 1
  fetchContractList()
}

/**
 * 分页变化
 */
const handlePageChange = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
  fetchContractList()
}

/**
 * 发起新委托
 */
const handleCreateEntrust = () => {
  resetCreateForm()
  createDialogVisible.value = true
}

/**
 * 选择律师
 */
const handleSelectLawyer = async () => {
  try {
    const data = await request.get('/lawyer/list', {
      params: { page: 1, page_size: 100 }
    })
    lawyerOptions.value = data.list || []
  } catch (e) {
    console.error('获取律师列表失败', e)
  }
}

/**
 * 提交创建委托
 */
const handleSubmitCreate = async () => {
  if (!createFormRef.value) return

  await createFormRef.value.validate(async (valid) => {
    if (!valid) return

    createLoading.value = true
    try {
      await request.post('/contract/create', createForm.value)
      ElMessage.success('委托提交成功')
      createDialogVisible.value = false
      resetCreateForm()
      fetchContractList()
    } catch (e) {
      console.error('提交委托失败', e)
    } finally {
      createLoading.value = false
    }
  })
}

/**
 * 重置创建表单
 */
const resetCreateForm = () => {
  createForm.value = {
    lawyer_id: null,
    title: '',
    description: '',
    amount: null
  }
  prefillLawyer.value = null
  createFormRef.value?.resetFields()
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
 * 取消委托
 */
const handleCancel = async (id) => {
  try {
    await ElMessageBox.confirm('确定要取消该委托吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/cancel/${id}`)
    ElMessage.success('委托已取消')
    detailDialogVisible.value = false
    fetchContractList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('取消委托失败', e)
    }
  }
}

/**
 * 接受委托
 */
const handleAccept = async (id) => {
  try {
    await ElMessageBox.confirm('确定要接受该委托吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/handle/${id}`, { action: 'accept' })
    ElMessage.success('委托已接受')
    detailDialogVisible.value = false
    fetchContractList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('接受委托失败', e)
    }
  }
}

/**
 * 拒绝委托
 */
const handleReject = async (id) => {
  try {
    await ElMessageBox.confirm('确定要拒绝该委托吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/handle/${id}`, { action: 'reject' })
    ElMessage.success('委托已拒绝')
    detailDialogVisible.value = false
    fetchContractList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('拒绝委托失败', e)
    }
  }
}

/**
 * 开始办理
 */
const handleStartProcess = async (id) => {
  try {
    await ElMessageBox.confirm('确定要开始办理该委托吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/status/${id}`, { status: 'processing' })
    ElMessage.success('已开始办理')
    detailDialogVisible.value = false
    fetchContractList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('开始办理失败', e)
    }
  }
}

/**
 * 标记完成
 */
const handleComplete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要标记该委托为已完成吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/status/${id}`, { status: 'completed' })
    ElMessage.success('委托已完成')
    detailDialogVisible.value = false
    fetchContractList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('标记完成失败', e)
    }
  }
}

/**
 * 上传合同
 */
const handleUploadContract = (item) => {
  uploadEntrustId.value = item.id
  uploadFile.value = null
  fileList.value = []
  uploadDialogVisible.value = true
}

/**
 * 合同上传前校验
 */
const beforeContractUpload = (file) => {
  const isPDF = file.type === 'application/pdf'
  const isDOC = file.type === 'application/msword' || file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
  const isLt10M = file.size / 1024 / 1024 < 10

  if (!isPDF && !isDOC) {
    ElMessage.error('只能上传 PDF、Word 格式文件')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('文件大小不能超过 10MB')
    return false
  }

  uploadFile.value = file
  return false
}

/**
 * 合同文件变化
 */
const handleContractChange = (file) => {
  uploadFile.value = file.raw
}

/**
 * 提交合同上传
 */
const handleSubmitUpload = async () => {
  if (!uploadFile.value) {
    ElMessage.warning('请选择要上传的文件')
    return
  }

  const formData = new FormData()
  formData.append('contract_file', uploadFile.value)

  uploadLoading.value = true
  try {
    await request.post(
      `/contract/upload/${uploadEntrustId.value}`,
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    )
    ElMessage.success('合同上传成功')
    uploadDialogVisible.value = false
    // 刷新详情
    if (currentDetail.value && currentDetail.value.id === uploadEntrustId.value) {
      currentDetail.value = await request.get(`/contract/detail/${uploadEntrustId.value}`)
    }
  } catch (e) {
    console.error('上传合同失败', e)
  } finally {
    uploadLoading.value = false
  }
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
 * 跳转律师详情
 */
const goToLawyerDetail = (lawyerUserId) => {
  // 需要通过律师用户ID找到律师记录ID
  router.push(`/lawyer/${lawyerUserId}`)
}

/**
 * 跳转用户详情
 */
const goToUserDetail = (userId) => {
  // 用户详情暂未开发，提示一下
  ElMessage.info('用户详情页开发中')
}

/**
 * 处理预填律师（从路由参数带入）
 */
const handlePrefillLawyer = async () => {
  const lawyerId = route.query.lawyer_id
  if (lawyerId) {
    try {
      prefillLawyer.value = await request.get(`/lawyer/detail/${lawyerId}`)
      createForm.value.lawyer_id = prefillLawyer.value.user_id
      createDialogVisible.value = true
    } catch (e) {
      console.error('获取律师信息失败', e)
    }
  }
}

// ========== 表单校验 ==========
const createRules = {
  lawyer_id: [{ required: true, message: '请选择律师', trigger: 'change' }],
  title: [
    { required: true, message: '请输入委托标题', trigger: 'blur' },
    { max: 200, message: '标题不能超过200字', trigger: 'blur' }
  ],
  description: [{ required: true, message: '请输入案件描述', trigger: 'blur' }]
}

// ========== 生命周期 ==========
onMounted(() => {
  fetchContractList()
  handlePrefillLawyer()
})
</script>

<style scoped>
.contract-container {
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

.page-header .header-left {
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

.filter-left {
  flex: 1;
}

.filter-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.view-tip {
  font-size: 14px;
  color: #909399;
}

/* 委托列表 */
.contract-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.contract-card {
  padding: 20px;
  transition: all 0.3s;
}

.contract-card:hover {
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.1);
}

.skeleton-card {
  min-height: 150px;
}

/* 卡片头部 */
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.contract-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
  cursor: pointer;
}

.contract-title:hover {
  color: #165DFF;
}

.card-header .header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.contract-tag {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 12px;
  line-height: 1.4;
}

.contract-tag.has-contract {
  background: #e8f7ed;
  color: #67c23a;
}

.contract-tag.no-contract {
  background: #fdf6ec;
  color: #e6a23c;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.create-time {
  font-size: 12px;
  color: #909399;
}

/* 卡片信息区 */
.card-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.parties {
  display: flex;
  align-items: center;
  gap: 12px;
}

.party-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.party-name {
  font-size: 14px;
  color: #303133;
}

.arrow {
  color: #909399;
  font-size: 16px;
}

.amount-value {
  font-size: 20px;
  font-weight: 600;
  color: #165DFF;
}

/* 卡片底部 */
.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}

.description {
  font-size: 12px;
  color: #909399;
  margin: 0;
  max-width: 60%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.actions {
  display: flex;
  gap: 8px;
}

/* 分页 */
.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}

/* 创建委托表单 */
.lawyer-prefill {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 委托详情 */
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

/* 合同区块（突出展示） */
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
  cursor: pointer;
  transition: all 0.2s;
}

.party-card:hover {
  background: #ecf2ff;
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

/* 上传合同 */
.upload-tip {
  font-size: 14px;
  color: #606266;
  margin-bottom: 16px;
}
</style>
