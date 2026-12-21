<template>
  <div class="lawyer-detail-container">
      <!-- 加载状态 -->
      <div v-if="loading" class="loading-state">
        <el-skeleton :rows="10" animated />
      </div>

      <!-- 错误状态 -->
      <div v-else-if="error" class="error-state card">
        <el-result
          icon="error"
          title="律师不存在"
          sub-title="该律师信息不存在或已被删除"
        >
          <template #extra>
            <el-button type="primary" @click="goBack">返回列表</el-button>
          </template>
        </el-result>
      </div>

      <!-- 律师详情 -->
      <div v-else-if="lawyer" class="detail-content">
        <!-- 顶部信息卡 -->
        <div class="info-card card">
          <div class="info-main">
            <!-- 左侧：头像 + 基本信息 + 底部按钮 -->
            <div class="info-left">
              <div class="info-top">
                <!-- 头像 -->
                <div class="avatar-section">
                  <el-avatar :size="100" :src="lawyer.avatar" fit="cover">
                    <el-icon :size="48"><UserFilled /></el-icon>
                  </el-avatar>
                </div>

                <!-- 基本信息 -->
                <div class="basic-info">
                  <div class="name-row">
                    <h1 class="lawyer-name">{{ lawyer.real_name }}</h1>
                    <el-tag size="large" class="field-tag">{{ lawyer.practice_field }}</el-tag>
                  </div>

                  <div class="info-grid">
                    <div class="info-item">
                      <span class="label">律所</span>
                      <span class="value">{{ lawyer.firm_name || '暂无' }}</span>
                    </div>
                    <div class="info-item">
                      <span class="label">地区</span>
                      <span class="value">{{ lawyer.region || '暂无' }}</span>
                    </div>
                    <div class="info-item">
                      <span class="label">执业年限</span>
                      <span class="value">{{ lawyer.practice_years }}年</span>
                    </div>
                    <div class="info-item">
                      <span class="label">执业证号</span>
                      <span class="value">{{ lawyer.license_number }}</span>
                    </div>
                    <div class="info-item">
                      <span class="label">办结案件</span>
                      <span class="value">{{ lawyer.case_count }}件</span>
                    </div>
                  </div>

                  <div class="rating-row">
                    <span class="label">综合评分</span>
                    <el-rate :model-value="lawyer.rating" disabled show-score />
                  </div>
                </div>
              </div>

              <!-- 底部操作按钮区 -->
              <div class="info-bottom">
                <!-- 普通用户按钮 -->
                <div v-if="userStore.isUser" class="user-action-row">
                  <el-button type="primary" size="large" @click="handleConsult">
                    <el-icon><ChatDotRound /></el-icon>
                    在线咨询
                  </el-button>
                  <el-button size="large" @click="handleEntrust">
                    <el-icon><FolderOpened /></el-icon>
                    发起委托
                  </el-button>
                </div>
                <!-- 管理员按钮 -->
                <div v-if="userStore.isAdmin" class="admin-chat-row">
                  <el-button type="primary" size="large" @click="handleChat">
                    <el-icon><ChatDotRound /></el-icon>
                    在线沟通
                  </el-button>
                </div>
                <div v-if="!userStore.isLoggedIn" class="login-tip">
                  请先登录后再进行操作
                </div>
              </div>
            </div>

            <!-- 右侧：统计卡片 + 管理按钮 -->
            <div v-if="userStore.isAdmin" class="info-right">
              <!-- 统计卡片 -->
              <div class="stats-card card">
                <div class="stats-title">
                  <span class="title-accent"></span>
                  <h3>律师今日业务统计</h3>
                </div>
                <div class="stats-list">
                  <div class="stats-item">
                    <div class="stats-left">
                      <div class="stats-icon chat-icon">
                        <el-icon><ChatDotRound /></el-icon>
                      </div>
                      <span class="stats-label">今日咨询数量</span>
                    </div>
                    <span class="stats-value">{{ todayStats.chatCount || 0 }}</span>
                  </div>
                  <div class="stats-item">
                    <div class="stats-left">
                      <div class="stats-icon folder-icon">
                        <el-icon><Folder /></el-icon>
                      </div>
                      <span class="stats-label">今日受托数量</span>
                    </div>
                    <span class="stats-value">{{ todayStats.trustCount || 0 }}</span>
                  </div>
                </div>
              </div>

              <!-- 管理按钮 -->
              <div class="admin-manage-row">
                <el-button type="primary" size="default" @click="handleEdit">
                  修改信息
                </el-button>
                <el-button type="danger" size="default" @click="handleDelete">
                  删除信息
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- 详细信息卡片 -->
        <div class="detail-card card">
          <h3 class="section-title">个人简介</h3>
          <div class="intro-content">
            {{ lawyer.introduction || '暂无个人简介' }}
          </div>
        </div>

        <div class="detail-card card">
          <h3 class="section-title">执业领域</h3>
          <div class="tags-section">
            <el-tag size="large">{{ lawyer.practice_field }}</el-tag>
          </div>
        </div>

        <div class="detail-card card">
          <h3 class="section-title">联系方式</h3>
          <div class="contact-grid">
            <div class="contact-item">
              <el-icon><Phone /></el-icon>
              <span>{{ lawyer.phone || '暂无' }}</span>
            </div>
            <div class="contact-item">
              <el-icon><Message /></el-icon>
              <span>{{ lawyer.email || '暂无' }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 委托弹窗 -->
      <el-dialog
        v-model="entrustDialogVisible"
        title="发起案件委托"
        width="500px"
        @close="resetEntrustForm"
      >
        <el-form
          ref="entrustFormRef"
          :model="entrustForm"
          :rules="entrustRules"
          label-width="100px"
        >
          <el-form-item label="委托标题" prop="title">
            <el-input
              v-model="entrustForm.title"
              placeholder="请输入委托标题"
              maxlength="200"
              show-word-limit
            />
          </el-form-item>
          <el-form-item label="案件描述" prop="description">
            <el-input
              v-model="entrustForm.description"
              type="textarea"
              :rows="4"
              placeholder="请详细描述案件情况"
            />
          </el-form-item>
          <el-form-item label="委托金额" prop="amount">
            <el-input-number
              v-model="entrustForm.amount"
              :precision="2"
              :min="0"
              :max="9999999"
              placeholder="请输入委托金额"
              style="width: 100%"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="entrustDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="submitEntrust" :loading="entrustLoading">提交委托</el-button>
        </template>
      </el-dialog>

      <!-- 律师编辑弹窗 -->
      <el-dialog
        v-model="editDialogVisible"
        title="编辑律师信息"
        width="600px"
        top="5vh"
        class="edit-dialog"
      >
        <el-form :model="editForm" label-width="100px" v-loading="editLoading">
          <el-form-item label="真实姓名">
            <el-input v-model="editForm.real_name" placeholder="请输入真实姓名" />
          </el-form-item>
          <el-form-item label="执业证号">
            <el-input v-model="editForm.license_number" placeholder="请输入执业证号" />
          </el-form-item>
          <el-form-item label="执业领域">
            <el-select v-model="editForm.practice_field" placeholder="请选择执业领域" style="width: 100%">
              <el-option v-for="field in practiceFields" :key="field" :label="field" :value="field" />
            </el-select>
          </el-form-item>
          <el-form-item label="执业年限">
            <el-input-number v-model="editForm.practice_years" :min="0" :max="100" style="width: 100%" />
          </el-form-item>
          <el-form-item label="律所名称">
            <el-input v-model="editForm.firm_name" placeholder="请输入律所名称" />
          </el-form-item>
          <el-form-item label="所在地区">
            <el-input v-model="editForm.region" placeholder="请输入所在地区" />
          </el-form-item>
          <el-form-item label="联系电话">
            <el-input v-model="editForm.phone" placeholder="请输入联系电话" />
          </el-form-item>
          <el-form-item label="电子邮箱">
            <el-input v-model="editForm.email" placeholder="请输入电子邮箱" />
          </el-form-item>
          <el-form-item label="评分">
            <el-input-number v-model="editForm.rating" :min="0" :max="5" :step="0.5" style="width: 100%" />
          </el-form-item>
          <el-form-item label="办结案件">
            <el-input-number v-model="editForm.case_count" :min="0" :max="99999" style="width: 100%" />
          </el-form-item>
          <el-form-item label="个人简介">
            <el-input
              v-model="editForm.introduction"
              type="textarea"
              :rows="5"
              placeholder="请输入个人简介"
            />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveEdit" :loading="editLoading">确认保存</el-button>
        </template>
      </el-dialog>
    </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

// 状态
const loading = ref(true)
const error = ref(false)
const lawyer = ref(null)

// 执业领域列表
const practiceFields = ref([])

// 今日统计数据
const todayStats = ref({
  chatCount: 0,
  trustCount: 0
})

// 编辑弹窗
const editDialogVisible = ref(false)
const editLoading = ref(false)
const editForm = ref({
  id: null,
  real_name: '',
  license_number: '',
  practice_field: '',
  practice_years: 0,
  firm_name: '',
  region: '',
  phone: '',
  email: '',
  rating: 5.0,
  case_count: 0,
  introduction: ''
})

// 委托弹窗
const entrustDialogVisible = ref(false)
const entrustLoading = ref(false)
const entrustFormRef = ref(null)

const entrustForm = ref({
  title: '',
  description: '',
  amount: null
})

const entrustRules = {
  title: [
    { required: true, message: '请输入委托标题', trigger: 'blur' },
    { max: 200, message: '标题不能超过200字', trigger: 'blur' }
  ]
}

/**
 * 计算是否可以发起咨询/委托
 */
const canConsult = computed(() => {
  return userStore.isLoggedIn && userStore.isUser
})

/**
 * 获取律师详情
 */
const fetchLawyerDetail = async () => {
  loading.value = true
  error.value = false

  try {
    // 校验ID合法性
    const lawyerId = parseInt(route.params.id)
    if (isNaN(lawyerId) || lawyerId <= 0) {
      error.value = true
      return
    }

    lawyer.value = await request.get(`/lawyer/detail/${lawyerId}`)
  } catch (e) {
    console.error('获取律师详情失败', e)
    error.value = true
  } finally {
    loading.value = false
  }
}

/**
 * 返回列表
 */
const goBack = () => {
  router.push('/lawyers')
}

/**
 * 发起在线咨询
 */
const handleConsult = async () => {
  // 检查登录状态
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }

  if (!userStore.isUser) {
    ElMessage.warning('只有普通用户可以发起咨询')
    return
  }

  try {
    const data = await request.post('/consult/session/create', {
      lawyer_id: lawyer.value.user_id
    })
    ElMessage.success('咨询会话创建成功')
    router.push(`/consult/${data.session_id}`)
  } catch (e) {
    console.error('创建咨询会话失败', e)
  }
}

/**
 * 发起委托
 */
const handleEntrust = async () => {
  // 检查登录状态
  if (!userStore.isLoggedIn) {
    ElMessage.warning('请先登录')
    router.push('/login')
    return
  }

  if (!userStore.isUser) {
    ElMessage.warning('只有普通用户可以发起委托')
    return
  }

  entrustDialogVisible.value = true
}

/**
 * 提交委托
 */
const submitEntrust = async () => {
  if (!entrustFormRef.value) return

  await entrustFormRef.value.validate(async (valid) => {
    if (!valid) return

    entrustLoading.value = true
    try {
      await request.post('/contract/create', {
        lawyer_id: lawyer.value.user_id,
        title: entrustForm.value.title,
        description: entrustForm.value.description,
        amount: entrustForm.value.amount
      })
      ElMessage.success('委托提交成功')
      entrustDialogVisible.value = false
      resetEntrustForm()
    } catch (e) {
      console.error('提交委托失败', e)
    } finally {
      entrustLoading.value = false
    }
  })
}

/**
 * 重置委托表单
 */
const resetEntrustForm = () => {
  entrustForm.value = {
    title: '',
    description: '',
    amount: null
  }
  entrustFormRef.value?.resetFields()
}

/**
 * 管理员在线沟通 - 先创建或获取会话，再跳转到咨询页面
 */
const handleChat = async () => {
  try {
    const data = await request.post('/consult/session/create', {
      lawyer_id: lawyer.value.user_id
    })
    ElMessage.success('咨询会话创建成功')
    router.push(`/consult/${data.session_id}`)
  } catch (e) {
    // 如果会话已存在，后端可能会返回已有会话，这里直接跳转到咨询列表
    console.error('创建咨询会话失败', e)
    router.push('/consult')
  }
}

/**
 * 打开编辑弹窗
 */
const handleEdit = () => {
  if (!lawyer.value) return
  editForm.value = {
    id: lawyer.value.id,
    real_name: lawyer.value.real_name,
    license_number: lawyer.value.license_number,
    practice_field: lawyer.value.practice_field,
    practice_years: lawyer.value.practice_years,
    firm_name: lawyer.value.firm_name || '',
    region: lawyer.value.region || '',
    phone: lawyer.value.phone || '',
    email: lawyer.value.email || '',
    rating: lawyer.value.rating,
    case_count: lawyer.value.case_count,
    introduction: lawyer.value.introduction || ''
  }
  editDialogVisible.value = true
}

/**
 * 保存编辑
 */
const saveEdit = async () => {
  if (!editForm.value.real_name) {
    ElMessage.warning('请输入真实姓名')
    return
  }
  if (!editForm.value.license_number) {
    ElMessage.warning('请输入执业证号')
    return
  }
  if (!editForm.value.practice_field) {
    ElMessage.warning('请选择执业领域')
    return
  }

  editLoading.value = true
  try {
    const updated = await request.put(`/lawyer/update/${editForm.value.id}`, editForm.value)
    ElMessage.success('律师信息修改成功')
    editDialogVisible.value = false
    // 刷新页面数据
    lawyer.value = updated
  } catch (e) {
    ElMessage.error(e.msg || '修改失败')
  } finally {
    editLoading.value = false
  }
}

/**
 * 删除律师
 */
const handleDelete = () => {
  ElMessageBox.confirm(
    '确认永久删除该律师档案？数据无法恢复',
    '删除确认',
    {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger'
    }
  ).then(async () => {
    try {
      await request.delete(`/lawyer/delete/${lawyer.value.id}`)
      ElMessage.success('删除成功')
      router.push('/lawyer/list')
    } catch (e) {
      ElMessage.error(e.msg || '删除失败')
    }
  }).catch(() => {
    // 用户取消，不做操作
  })
}

/**
 * 获取执业领域列表
 */
const fetchPracticeFields = async () => {
  try {
    const data = await request.get('/lawyer/fields')
    practiceFields.value = data
  } catch (e) {
    console.error('获取执业领域失败', e)
  }
}

/**
 * 获取今日统计数据
 */
const fetchTodayStats = async () => {
  if (!userStore.isAdmin || !lawyer.value) return
  try {
    const [chatStats, trustStats] = await Promise.all([
      request.get(`/lawyer/stats/chat/${lawyer.value.id}`),
      request.get(`/lawyer/stats/trust/${lawyer.value.id}`)
    ])
    todayStats.value.chatCount = chatStats.count || 0
    todayStats.value.trustCount = trustStats.count || 0
  } catch (e) {
    console.error('获取统计数据失败', e)
  }
}

// 页面挂载时获取数据
onMounted(() => {
  fetchLawyerDetail().then(() => {
    if (userStore.isAdmin) {
      fetchTodayStats()
      fetchPracticeFields()
    }
  })
})
</script>

<style scoped>
.lawyer-detail-container {
  padding: 0;
}

/* 加载状态 */
.loading-state {
  padding: 20px;
  background: #fff;
  border-radius: 8px;
}

/* 错误状态 */
.error-state {
  padding: 60px 20px;
}

/* 顶部信息卡 */
.info-card {
  padding: 32px;
  margin-bottom: 20px;
}

.info-main {
  display: flex;
  gap: 32px;
  align-items: stretch;
}

/* 左侧区域 */
.info-left {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-width: 0;
}

.info-top {
  display: flex;
  gap: 32px;
  align-items: flex-start;
}

.avatar-section {
  flex-shrink: 0;
}

.basic-info {
  flex: 1;
  min-width: 0;
}

.name-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 20px;
}

.lawyer-name {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.field-tag {
  background: #e6f0ff;
  color: #165DFF;
  border: none;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 200px);
  gap: 16px;
  margin-bottom: 20px;
}

.info-item {
  display: flex;
  font-size: 14px;
}

.info-item .label {
  color: #909399;
  width: 70px;
  flex-shrink: 0;
}

.info-item .value {
  color: #606266;
}

.rating-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 14px;
}

.rating-row .label {
  color: #909399;
}

/* 底部按钮区 */
.info-bottom {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px solid #f0f0f0;
}

.user-action-row {
  display: flex;
  gap: 12px;
}

.admin-chat-row {
  display: flex;
}

.login-tip {
  font-size: 12px;
  color: #909399;
  text-align: center;
}

/* 详情卡片 */
.detail-card {
  padding: 24px;
  margin-bottom: 20px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 16px 0;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.intro-content {
  font-size: 14px;
  color: #606266;
  line-height: 1.8;
}

.tags-section {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.tags-section .el-tag {
  background: #e6f0ff;
  color: #165DFF;
  border: none;
}

.contact-grid {
  display: flex;
  gap: 32px;
}

.contact-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
}

.contact-item .el-icon {
  color: #165DFF;
}

/* 右侧区域 */
.info-right {
  width: 280px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* 右侧统计卡片 */
.stats-card {
  padding: 20px;
}

.stats-title {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
}

.stats-title .title-accent {
  width: 4px;
  height: 20px;
  background: #165DFF;
  border-radius: 2px;
  margin-right: 10px;
}

.stats-title h3 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.stats-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.stats-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  background: #f7f8fa;
  border-radius: 8px;
}

.stats-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stats-icon {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
}

.chat-icon {
  background: #ecf2ff;
  color: #165DFF;
}

.folder-icon {
  background: #e8f7ee;
  color: #00b42a;
}

.stats-label {
  font-size: 13px;
  color: #606266;
}

.stats-value {
  font-size: 22px;
  font-weight: 600;
  color: #165DFF;
}

/* 管理按钮行 */
.admin-manage-row {
  display: flex;
  gap: 12px;
  justify-content: center;
}

.admin-manage-row .el-button {
  flex: 1;
  border-radius: 6px;
}

.admin-manage-row .el-button--primary {
  background: #165DFF;
  border-color: #165DFF;
}

.admin-manage-row .el-button--primary:hover {
  background: #4080ff;
  border-color: #4080ff;
}

.admin-manage-row .el-button--danger {
  background: #f56c6c;
  border-color: #f56c6c;
}

.admin-manage-row .el-button--danger:hover {
  background: #f78989;
  border-color: #f78989;
}

/* 编辑弹窗 */
.edit-dialog :deep(.el-dialog__body) {
  max-height: 70vh;
  overflow-y: auto;
}
</style>
