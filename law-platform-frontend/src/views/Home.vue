<template>
  <div class="home-container">
    <!-- 骨架屏加载状态 -->
    <div v-if="loading" class="home-skeleton">
      <el-skeleton :rows="8" animated style="padding: 20px;" />
    </div>

    <template v-else>
      <!-- 欢迎区域 -->
      <div class="welcome-section">
        <div class="welcome-content">
          <h2>欢迎回来，{{ userStore.userInfo?.username || '用户' }}</h2>
          <p v-if="userStore.isUser">为您提供专业的法律咨询服务</p>
          <p v-else-if="userStore.isLawyer">您有新的咨询等待处理</p>
          <p v-else>系统管理后台</p>
        </div>
      </div>

      <!-- 快捷入口 -->
      <div class="quick-entry">
        <el-row :gutter="20" align="stretch">
          <el-col :span="6" v-if="userStore.isUser">
            <router-link to="/lawyer/list" class="entry-card">
              <el-icon class="entry-icon"><User /></el-icon>
              <span class="entry-title">找律师</span>
              <span class="entry-desc">浏览并选择专业律师</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isUser">
            <router-link to="/consult" class="entry-card">
              <el-icon class="entry-icon"><ChatDotRound /></el-icon>
              <span class="entry-title">我的咨询</span>
              <span class="entry-desc">查看咨询进度</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isUser">
            <router-link to="/contract" class="entry-card">
              <el-icon class="entry-icon"><FolderOpened /></el-icon>
              <span class="entry-title">我的案件与合同</span>
              <span class="entry-desc">查看我的委托与合同</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isLawyer">
            <router-link to="/contract" class="entry-card">
              <el-icon class="entry-icon"><FolderOpened /></el-icon>
              <span class="entry-title">案件委托与合同管理</span>
              <span class="entry-desc">委托案件与合同一站式管理</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="!userStore.isAdmin">
            <router-link to="/case-search" class="entry-card">
              <el-icon class="entry-icon"><Document /></el-icon>
              <span class="entry-title">案例检索</span>
              <span class="entry-desc">查找相似判例</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isAdmin">
            <router-link to="/contract" class="entry-card">
              <el-icon class="entry-icon"><Document /></el-icon>
              <span class="entry-title">案例委托与合同管理</span>
              <span class="entry-desc">全平台委托与合同统一管理、进度查看</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isLawyer">
            <div class="entry-card" @click="goToRunningCase">
              <el-icon class="entry-icon"><Suitcase /></el-icon>
              <span class="entry-title">在办案件信息</span>
              <span class="entry-desc">快速管理已承接委托案件</span>
            </div>
          </el-col>
          <el-col :span="6" v-if="userStore.isLawyer">
            <div class="entry-card" @click="goToIncomeStatistics">
              <el-icon class="entry-icon"><Wallet /></el-icon>
              <span class="entry-title">收益统计</span>
              <span class="entry-desc">查看已办结案件累计收入</span>
            </div>
          </el-col>
          <el-col :span="6" v-if="userStore.isAdmin">
            <router-link to="/stats" class="entry-card">
              <el-icon class="entry-icon"><DataLine /></el-icon>
              <span class="entry-title">数据统计</span>
              <span class="entry-desc">平台数据概览</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isAdmin">
            <router-link to="/lawyer/list" class="entry-card">
              <el-icon class="entry-icon"><User /></el-icon>
              <span class="entry-title">律师管理</span>
              <span class="entry-desc">律师档案新增、编辑、删除维护</span>
            </router-link>
          </el-col>
          <el-col :span="6" v-if="userStore.isAdmin">
            <router-link to="/knowledge" class="entry-card">
              <el-icon class="entry-icon"><Document /></el-icon>
              <span class="entry-title">知识库管理</span>
              <span class="entry-desc">新增、编辑、删除平台法律知识智能检索内容</span>
            </router-link>
          </el-col>
        </el-row>
      </div>

      <!-- 今日消息 -->
      <div class="recent-section">
        <h3 class="section-title">今日消息</h3>

        <!-- 律师专属业务统计卡片 -->
        <template v-if="userStore.isLawyer">
          <el-row :gutter="20">
            <el-col :span="8">
              <div class="stat-card clickable" @click="goToConsult">
                <div class="stat-icon" style="background: #e6f0ff;">
                  <el-icon :size="32" color="#165DFF"><ChatDotRound /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ lawyerStats.unread_message_count || 0 }}</span>
                  <span class="stat-label">未读咨询消息</span>
                </div>
                <el-badge
                  v-if="lawyerStats.unread_message_count > 0"
                  :value="lawyerStats.unread_message_count"
                  :max="99"
                  class="stat-badge"
                />
              </div>
            </el-col>
            <el-col :span="8">
              <div class="stat-card clickable" @click="showLawyerPendingTrustDialog">
                <div class="stat-icon" style="background: #f0f9e6;">
                  <el-icon :size="32" color="#67c23a"><FolderOpened /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ lawyerStats.pending_entrust_count || 0 }}</span>
                  <span class="stat-label">待审核委托申请</span>
                </div>
                <el-badge
                  v-if="lawyerStats.pending_entrust_unread > 0"
                  class="stat-badge"
                />
              </div>
            </el-col>
            <el-col :span="8">
              <div class="stat-card clickable" @click="goToContract">
                <div class="stat-icon" style="background: #fff7e6;">
                  <el-icon :size="32" color="#e6a23c;"><Document /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ lawyerStats.processing_case_count || 0 }}</span>
                  <span class="stat-label">在办案件总数</span>
                </div>
              </div>
            </el-col>
          </el-row>
        </template>

        <!-- 管理员今日消息统计卡片 -->
        <template v-else-if="userStore.isAdmin">
          <el-row :gutter="20" align="stretch">
            <el-col :span="6">
              <div class="stat-card clickable" @click="showTodayChatDialog">
                <div class="stat-icon" style="background: #e6f0ff;">
                  <el-icon :size="32" color="#165DFF"><ChatDotRound /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ adminTodayStats.today_chat || 0 }}</span>
                  <span class="stat-label">新增咨询对话数</span>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card clickable" @click="showTodayContractDialog">
                <div class="stat-icon" style="background: #f0f9e6;">
                  <el-icon :size="32" color="#67c23a"><FolderOpened /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ adminTodayStats.today_contract || 0 }}</span>
                  <span class="stat-label">新增案例委托数量</span>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card clickable" @click="showTodayUserDialog">
                <div class="stat-icon" style="background: #f5f5f5;">
                  <el-icon :size="32" color="#909399"><User /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ adminTodayStats.today_user || 0 }}</span>
                  <span class="stat-label">新增用户数量</span>
                </div>
              </div>
            </el-col>
            <el-col :span="6">
              <div class="stat-card clickable" @click="showTodayLawyerDialog">
                <div class="stat-icon" style="background: #fff7e6;">
                  <el-icon :size="32" color="#e6a23c;"><Briefcase /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ adminTodayStats.today_lawyer || 0 }}</span>
                  <span class="stat-label">新增律师数量</span>
                </div>
              </div>
            </el-col>
          </el-row>
        </template>

        <!-- 用户专属业务统计卡片 -->
        <template v-else-if="userStore.isUser">
          <el-row :gutter="20">
            <el-col :span="8">
              <div class="stat-card clickable" @click="goToMyConsult">
                <div class="stat-icon" style="background: #e6f0ff;">
                  <el-icon :size="32" color="#165DFF"><ChatDotRound /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ userStats.unread_message_count || 0 }}</span>
                  <span class="stat-label">未读回复消息</span>
                </div>
                <el-badge
                  v-if="userStats.unread_message_count > 0"
                  :value="userStats.unread_message_count"
                  :max="99"
                  class="stat-badge"
                />
              </div>
            </el-col>
            <el-col :span="8">
              <div class="stat-card clickable" @click="goToEntrustProgress">
                <div class="stat-icon" style="background: #f0f9e6;">
                  <el-icon :size="32" color="#67c23a"><FolderOpened /></el-icon>
                </div>
                <div class="stat-info">
                  <span class="stat-value">{{ userStats.unread_entrust_progress_count || 0 }}</span>
                  <span class="stat-label">案件委托新进展提醒</span>
                </div>
                <el-badge
                  v-if="userStats.unread_entrust_progress_count > 0"
                  :value="userStats.unread_entrust_progress_count"
                  :max="99"
                  class="stat-badge"
                />
              </div>
            </el-col>
          </el-row>
        </template>
      </div>

      <!-- 今日新增咨询会话明细弹窗 -->
      <el-dialog v-model="chatDialogVisible" title="今日新增咨询对话明细" width="700px" top="5vh">
        <div class="dialog-content" v-loading="dialogLoading">
          <el-empty v-if="chatList.length === 0" description="今日暂无新增咨询对话" />
          <div v-else class="detail-list">
            <div v-for="item in chatList" :key="item.id" class="detail-item">
              <div class="detail-row">
                <span class="detail-label">会话时间：</span>
                <span class="detail-value">{{ item.create_time }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">发起用户：</span>
                <span class="detail-value">{{ item.user_info?.username || '-' }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">对接律师：</span>
                <span class="detail-value">{{ item.lawyer_info?.real_name || '-' }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">咨询内容：</span>
                <span class="detail-value content">{{ item.latest_message }}</span>
              </div>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="chatDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 今日新增委托明细弹窗 -->
      <el-dialog v-model="contractDialogVisible" title="今日新增委托明细" width="700px" top="5vh">
        <div class="dialog-content" v-loading="dialogLoading">
          <el-empty v-if="contractList.length === 0" description="今日暂无新增委托" />
          <div v-else class="detail-list">
            <div v-for="item in contractList" :key="item.id" class="detail-item">
              <div class="detail-row">
                <span class="detail-label">委托时间：</span>
                <span class="detail-value">{{ item.create_time }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">委托人：</span>
                <span class="detail-value">{{ item.user_info?.username || '-' }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">承接律师：</span>
                <span class="detail-value">{{ item.lawyer_info?.real_name || '-' }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">委托案由：</span>
                <span class="detail-value">{{ item.title }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">当前状态：</span>
                <el-tag :style="getContractStatusStyle(item.status)" size="small">
                  {{ getContractStatusText(item.status) }}
                </el-tag>
              </div>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="contractDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 今日新增用户明细弹窗 -->
      <el-dialog v-model="userDialogVisible" title="今日新增注册用户明细" width="600px" top="5vh">
        <div class="dialog-content" v-loading="dialogLoading">
          <el-empty v-if="userList.length === 0" description="今日暂无新注册用户" />
          <div v-else class="detail-list">
            <div v-for="item in userList" :key="item.user_id" class="detail-item">
              <div class="detail-row">
                <span class="detail-label">注册时间：</span>
                <span class="detail-value">{{ item.create_time }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">用户名：</span>
                <span class="detail-value">{{ item.username }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">联系方式：</span>
                <span class="detail-value">{{ item.phone }}</span>
              </div>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="userDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 律师待审核委托明细弹窗 -->
      <el-dialog v-model="pendingTrustDialogVisible" title="待审核委托申请明细" width="700px" top="5vh" @close="handlePendingTrustDialogClose">
        <div class="dialog-content" v-loading="dialogLoading">
          <el-empty v-if="pendingTrustList.length === 0" description="暂无待审核委托申请" />
          <div v-else class="detail-list">
            <div v-for="item in pendingTrustList" :key="item.id" class="detail-item">
              <div class="detail-row">
                <span class="detail-label">提交时间：</span>
                <span class="detail-value">{{ item.create_time }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">提交用户：</span>
                <span class="detail-value">{{ item.user_info?.username || '-' }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">委托案由：</span>
                <span class="detail-value">{{ item.title }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">当前状态：</span>
                <el-tag :style="getContractStatusStyle(item.status)" size="small">
                  {{ getContractStatusText(item.status) }}
                </el-tag>
              </div>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="pendingTrustDialogVisible = false">关闭</el-button>
          <el-button type="primary" @click="goToContractFromDialog">去审核</el-button>
        </template>
      </el-dialog>

      <!-- 今日新增律师明细弹窗 -->
      <el-dialog v-model="lawyerDialogVisible" title="今日新增注册律师明细" width="700px" top="5vh">
        <div class="dialog-content" v-loading="dialogLoading">
          <el-empty v-if="lawyerList.length === 0" description="今日暂无新注册律师" />
          <div v-else class="detail-list">
            <div v-for="item in lawyerList" :key="item.user_id" class="detail-item lawyer-item">
              <div class="detail-row">
                <span class="detail-label">注册时间：</span>
                <span class="detail-value">{{ item.create_time }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">律师姓名：</span>
                <span class="detail-value">{{ item.real_name }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">所属律所：</span>
                <span class="detail-value">{{ item.firm_name }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">擅长领域：</span>
                <span class="detail-value">{{ item.practice_field }}</span>
              </div>
              <div class="detail-row">
                <span class="detail-label">执业年限：</span>
                <span class="detail-value">{{ item.years_of_practice > 0 ? item.years_of_practice + '年' : '未填写' }}</span>
              </div>
            </div>
          </div>
        </div>
        <template #footer>
          <el-button @click="lawyerDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>
    </template>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { ElMessage } from 'element-plus'
import { User, ChatDotRound, FolderOpened, Document, DataLine, Message, Suitcase, Wallet, Briefcase } from '@element-plus/icons-vue'
import request from '@/api/request'

const router = useRouter()
const userStore = useUserStore()

const loading = ref(false)

const stats = ref({
  total_consult_session: 0,
  today_new_consult: 0,
  total_message: 0
})

const lawyerCount = ref(0)

const lawyerStats = ref({
  unread_message_count: 0,
  pending_entrust_count: 0,
  pending_entrust_unread: 0,
  processing_case_count: 0
})

const userStats = ref({
  unread_message_count: 0,
  unread_entrust_progress_count: 0
})

// 管理员今日统计
const adminTodayStats = ref({
  today_chat: 0,
  today_contract: 0,
  today_user: 0,
  today_lawyer: 0
})

// 弹窗相关数据
const chatDialogVisible = ref(false)
const contractDialogVisible = ref(false)
const userDialogVisible = ref(false)
const lawyerDialogVisible = ref(false)
const pendingTrustDialogVisible = ref(false)

const chatList = ref([])
const contractList = ref([])
const userList = ref([])
const lawyerList = ref([])
const pendingTrustList = ref([])

const dialogLoading = ref(false)

// 弹窗显示方法
const showTodayChatDialog = async () => {
  chatDialogVisible.value = true
  dialogLoading.value = true
  try {
    const data = await request.get('/stats/today/chat')
    chatList.value = data.list || []
  } catch (e) {
    ElMessage.error('获取咨询会话明细失败')
  } finally {
    dialogLoading.value = false
  }
}

const showTodayContractDialog = async () => {
  contractDialogVisible.value = true
  dialogLoading.value = true
  try {
    const data = await request.get('/stats/today/contract')
    contractList.value = data.list || []
  } catch (e) {
    ElMessage.error('获取委托明细失败')
  } finally {
    dialogLoading.value = false
  }
}

const showTodayUserDialog = async () => {
  userDialogVisible.value = true
  dialogLoading.value = true
  try {
    const data = await request.get('/stats/today/user')
    userList.value = data.list || []
  } catch (e) {
    ElMessage.error('获取用户明细失败')
  } finally {
    dialogLoading.value = false
  }
}

const showTodayLawyerDialog = async () => {
  lawyerDialogVisible.value = true
  dialogLoading.value = true
  try {
    const data = await request.get('/stats/today/lawyer')
    lawyerList.value = data.list || []
  } catch (e) {
    ElMessage.error('获取律师明细失败')
  } finally {
    dialogLoading.value = false
  }
}

const showLawyerPendingTrustDialog = async () => {
  pendingTrustDialogVisible.value = true
  dialogLoading.value = true
  try {
    const data = await request.get('/contract/list', { params: { status: 'pending' } })
    pendingTrustList.value = data.list || []
  } catch (e) {
    ElMessage.error('获取待审核委托失败')
  } finally {
    dialogLoading.value = false
  }
}

const handlePendingTrustDialogClose = async () => {
  try {
    await request.put('/lawyer/trust/read')
    const statsData = await request.get('/stats/lawyer-home')
    lawyerStats.value = statsData || lawyerStats.value
  } catch (e) {
    ElMessage.error('更新委托状态失败')
  }
}

const goToContractFromDialog = () => {
  pendingTrustDialogVisible.value = false
  router.push('/contract')
}

// 委托状态样式
const getContractStatusStyle = (status) => {
  const statusMap = {
    pending: { bg: '#ecf2ff', color: '#165DFF' },
    accepted: { bg: '#165DFF', color: '#ffffff' },
    processing: { bg: '#0e42d2', color: '#ffffff' },
    completed: { bg: '#e8f7ee', color: '#00b42a' },
    canceled: { bg: '#f2f3f5', color: '#909399' }
  }
  const s = statusMap[status] || { bg: '#f2f3f5', color: '#909399' }
  return { background: s.bg, color: s.color, border: 'none' }
}

const getContractStatusText = (status) => {
  const textMap = {
    pending: '待确认',
    accepted: '已接受',
    processing: '办理中',
    completed: '已完成',
    canceled: '已取消'
  }
  return textMap[status] || status
}

const goToConsult = () => {
  router.push('/consult')
}

const goToMyConsult = () => {
  router.push('/consult')
}

const goToContract = () => {
  router.push('/contract')
}

const goToEntrustProgress = () => {
  router.push('/entrust-progress')
}

const goToRunningCase = () => {
  router.push('/manage-running-case')
}

const goToIncomeStatistics = () => {
  router.push('/income-statistics')
}

onMounted(async () => {
  loading.value = true
  try {
    if (userStore.isAdmin) {
      // 获取今日统计数据
      const [chatData, contractData, userData, lawyerData] = await Promise.all([
        request.get('/stats/today/chat'),
        request.get('/stats/today/contract'),
        request.get('/stats/today/user'),
        request.get('/stats/today/lawyer')
      ])
      adminTodayStats.value = {
        today_chat: chatData?.total || 0,
        today_contract: contractData?.total || 0,
        today_user: userData?.total || 0,
        today_lawyer: lawyerData?.total || 0
      }
    } else if (userStore.isLawyer) {
      const statsData = await request.get('/stats/lawyer-home')
      lawyerStats.value = statsData || lawyerStats.value
    } else if (userStore.isUser) {
      const data = await request.get('/stats/user-home')
      userStats.value = data || userStats.value
    }
  } catch (e) {
    ElMessage.warning('首页统计数据加载失败，请刷新页面')
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.home-container {
  min-height: 100%;
  padding: 0;
}

.home-skeleton {
  background: #ffffff;
  border-radius: 8px;
  min-height: 400px;
}

.welcome-section {
  background: linear-gradient(135deg, #165DFF 0%, #3b82f6 100%);
  border-radius: 8px;
  padding: 40px;
  margin-bottom: 24px;
  color: #ffffff;
}

.welcome-content h2 {
  font-size: 28px;
  margin-bottom: 8px;
}

.welcome-content p {
  font-size: 14px;
  opacity: 0.9;
}

.quick-entry {
  margin-bottom: 24px;
}

.quick-entry :deep(.el-col) {
  margin-bottom: 20px;
}

.quick-entry :deep(.el-col > *) {
  height: 100%;
}

.entry-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 32px 20px;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  text-decoration: none;
  transition: all 0.3s;
  height: 100%;
  box-sizing: border-box;
}

.entry-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

.entry-card.entry-card-placeholder {
  cursor: default;
  pointer-events: none;
}

.entry-card.entry-card-placeholder:hover {
  transform: none;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.entry-icon {
  font-size: 48px;
  color: #165DFF;
  margin-bottom: 16px;
}

.entry-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.entry-desc {
  font-size: 14px;
  color: #909399;
}

.section-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
}

.recent-section {
  margin-top: 24px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 24px;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  position: relative;
}

.stat-card.clickable {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-card.clickable:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

.stat-badge {
  position: absolute;
  top: 16px;
  right: 24px;
}

.stat-icon {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
}

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

/* 弹窗样式 */
.dialog-content {
  max-height: 60vh;
  overflow-y: auto;
}

.detail-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-item {
  background: #f5f7fa;
  border-radius: 6px;
  padding: 16px;
}

.detail-item.lawyer-item {
  background: linear-gradient(135deg, #fff7e6 0%, #fffbf0 100%);
  border: 1px solid #ffe7b0;
}

.detail-row {
  display: flex;
  align-items: flex-start;
  margin-bottom: 8px;
}

.detail-row:last-child {
  margin-bottom: 0;
}

.detail-label {
  font-size: 13px;
  color: #909399;
  width: 80px;
  flex-shrink: 0;
}

.detail-value {
  font-size: 13px;
  color: #303133;
}

.detail-value.content {
  flex: 1;
  word-break: break-all;
}

/* 弹窗标题左侧装饰条 */
:deep(.el-dialog__header) {
  border-left: 4px solid #165DFF;
  padding-left: 16px;
  margin-right: 0;
}

:deep(.el-dialog__title) {
  font-weight: 600;
  color: #303133;
}
</style>
