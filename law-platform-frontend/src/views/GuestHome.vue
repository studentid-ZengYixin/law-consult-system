<!--
  路由标识：meta:{public:true}
  游客首页 - 无需登录即可浏览
-->
<template>
  <div class="guest-home">
      <!-- 主视觉横幅 -->
      <div class="hero-banner">
        <div class="hero-content">
          <div class="hero-text">
            <h1 class="hero-title">法律咨询资讯平台</h1>
            <p class="hero-subtitle">无需登录即可浏览律师、判例、普法知识</p>
          </div>
          <div class="hero-consult" @click="showConsultTip">
            <div class="hero-consult-icon">
              <el-icon :size="32" color="#165DFF"><ChatDotRound /></el-icon>
            </div>
            <span class="hero-consult-text">快速咨询入口</span>
          </div>
        </div>
      </div>

      <!-- 全局快速检索框 -->
      <div class="search-bar card">
        <div class="search-inner">
          <el-input
            v-model="searchKeyword"
            placeholder="请输入关键词检索判例"
            size="large"
            class="search-input"
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button type="primary" size="large" @click="handleSearch">
            搜索
          </el-button>
        </div>
      </div>

      <!-- 主内容区域 -->
      <el-row :gutter="20" class="main-content">
        <!-- 左侧功能区 -->
        <el-col :span="5">
          <div class="side-panel card">
            <!-- 当前位置 -->
            <div class="location-section">
              <div class="location-icon">
                <el-icon :size="24" color="#165DFF"><MapLocation /></el-icon>
              </div>
              <span class="location-text">南昌</span>
              <el-button type="primary" class="location-btn" @click="goLawyerListWithRegion('南昌')">
                进入南昌分站 →
              </el-button>
            </div>

            <!-- 热门城市律师 -->
            <div class="hot-section">
              <h3 class="hot-title">热门城市律师</h3>
              <div class="hot-tags">
                <span
                  v-for="city in hotCities"
                  :key="city"
                  class="hot-tag"
                  @click="goLawyerListWithRegion(city)"
                >
                  {{ city }}
                </span>
              </div>
            </div>

            <!-- 热门法律知识 -->
            <div class="hot-section">
              <h3 class="hot-title">热门法律知识</h3>
              <div class="hot-tags">
                <span
                  v-for="knowledge in hotKnowledge"
                  :key="knowledge"
                  class="hot-tag"
                  @click="goKnowledgeWithKeyword(knowledge)"
                >
                  {{ knowledge }}
                </span>
              </div>
            </div>
          </div>
        </el-col>

        <!-- 右侧四大功能卡片 -->
        <el-col :span="19">
          <el-row :gutter="20" class="feature-row">
            <!-- 热门律师推荐卡片 -->
            <el-col :span="8">
              <div class="feature-card" @click="goLawyerList">
                <div class="feature-header">
                  <h3 class="feature-title">热门律师推荐</h3>
                  <span class="feature-more">查看更多 →</span>
                </div>
                <div class="feature-body">
                  <div v-if="loading.lawyer" class="skeleton-wrap">
                    <el-skeleton v-for="i in 6" :key="i" :rows="1" animated />
                  </div>
                  <div v-else class="lawyer-grid">
                    <div
                      v-for="lawyer in lawyerList"
                      :key="lawyer.id"
                      class="lawyer-item"
                      @click.stop="showLawyerDetail(lawyer)"
                    >
                      <el-avatar :size="40" :src="getFullImg(lawyer.avatar)">
                        <el-icon><User /></el-icon>
                      </el-avatar>
                      <div class="lawyer-info">
                        <span class="lawyer-name">{{ lawyer.real_name }}</span>
                        <span class="lawyer-field">{{ lawyer.practice_field }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>

            <!-- 经典判例卡片 -->
            <el-col :span="8">
              <div class="feature-card" @click="goCaseSearch">
                <div class="feature-header">
                  <h3 class="feature-title">经典判例</h3>
                  <span class="feature-more">查看更多 →</span>
                </div>
                <div class="feature-body case-body">
                  <div v-if="loading.case" class="skeleton-wrap">
                    <el-skeleton v-for="i in 5" :key="i" :rows="2" animated />
                  </div>
                  <div v-else class="case-list-mini">
                    <div
                      v-for="item in caseList"
                      :key="item.id"
                      class="case-item-mini"
                      @click.stop="showCaseDetail(item)"
                    >
                      <span class="case-dot"></span>
                      <span class="case-title-mini">{{ item.title }}</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>

            <!-- 法律知识智能检索卡片 -->
            <el-col :span="8">
              <div class="feature-card" @click="goKnowledge">
                <div class="feature-header">
                  <h3 class="feature-title">法律知识智能检索</h3>
                  <span class="feature-more">查看更多 →</span>
                </div>
                <div class="feature-body">
                  <div v-if="loading.knowledge" class="skeleton-wrap">
                    <el-skeleton v-for="i in 5" :key="i" :rows="2" animated />
                  </div>
                  <div v-else class="knowledge-list-mini">
                    <div
                      v-for="item in knowledgeList"
                      :key="item.id"
                      class="knowledge-item-mini"
                      @click.stop="showKnowledgeDetail(item)"
                    >
                      <h4 class="knowledge-title-mini">{{ item.title }}</h4>
                      <p class="knowledge-desc-mini">{{ item.content_summary }}</p>
                    </div>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-col>
      </el-row>

      <!-- 底部页脚 -->
      <footer class="footer">
        <div class="footer-content">
          <div class="footer-info">
            <h4 class="footer-logo">法律咨询资讯平台</h4>
            <p class="footer-desc">
              专业、便捷、高效的法律服务平台，汇聚优质律师资源，提供权威法律资讯
            </p>
          </div>
        </div>
        <div class="footer-copyright">
          <p>© 2026 法律咨询资讯平台 版权所有</p>
        </div>
      </footer>

      <!-- 判例详情弹窗 -->
      <el-dialog
        v-model="caseDetailVisible"
        title="判例详情"
        width="900px"
        top="5vh"
        class="case-detail-dialog"
      >
        <div v-loading="loading.caseDetail" class="case-detail-content">
          <template v-if="currentCase">
            <div class="detail-header">
              <h3 class="detail-title">{{ currentCase.title }}</h3>
              <div class="detail-meta">
                <span class="case-number">案号：{{ currentCase.case_number }}</span>
                <el-tag size="small" type="primary" effect="light">{{ currentCase.case_type }}</el-tag>
              </div>
            </div>
            <div class="detail-section">
              <h4 class="section-title">案情事实</h4>
              <p class="section-content">{{ currentCase.facts }}</p>
            </div>
            <div class="detail-section">
              <h4 class="section-title">判决结果</h4>
              <p class="section-content judgment-text">{{ currentCase.judgment }}</p>
            </div>
            <div class="detail-section">
              <h4 class="section-title">法律依据</h4>
              <p class="section-content">{{ currentCase.legal_basis }}</p>
            </div>
          </template>
        </div>
        <template #footer>
          <el-button @click="caseDetailVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 律师详情弹窗 -->
      <el-dialog
        v-model="lawyerDetailVisible"
        title="律师详情"
        width="800px"
        top="5vh"
        class="lawyer-detail-dialog"
      >
        <div v-loading="loading.lawyerDetail" class="lawyer-detail-content">
          <template v-if="currentLawyer">
            <div class="lawyer-profile-header">
              <el-avatar :size="80" :src="getFullImg(currentLawyer.avatar)">
                <el-icon :size="40"><User /></el-icon>
              </el-avatar>
              <div class="lawyer-profile-info">
                <h3 class="lawyer-name-large">{{ currentLawyer.real_name }}</h3>
                <div class="lawyer-tags">
                  <el-tag size="small" type="primary" effect="light">{{ currentLawyer.practice_field }}</el-tag>
                  <span class="lawyer-rating">
                    <el-icon color="#f5a623"><Star /></el-icon>
                    {{ currentLawyer.rating }}
                  </span>
                </div>
                <p class="lawyer-firm">{{ currentLawyer.firm_name }}</p>
              </div>
            </div>

            <div class="lawyer-stats">
              <div class="stat-item">
                <span class="stat-value">{{ currentLawyer.practice_years }}</span>
                <span class="stat-label">执业年限</span>
              </div>
              <div class="stat-item">
                <span class="stat-value">{{ currentLawyer.case_count }}</span>
                <span class="stat-label">办结案件</span>
              </div>
              <div class="stat-item">
                <span class="stat-value">{{ currentLawyer.region || '暂无' }}</span>
                <span class="stat-label">所在地区</span>
              </div>
            </div>

            <div class="detail-section">
              <h4 class="section-title">个人简介</h4>
              <p class="section-content">{{ currentLawyer.introduction || '暂无简介' }}</p>
            </div>

            <div class="detail-section">
              <h4 class="section-title">执业信息</h4>
              <div class="info-grid">
                <div class="info-item">
                  <span class="label">执业证号</span>
                  <span class="value">{{ currentLawyer.license_number }}</span>
                </div>
                <div class="info-item">
                  <span class="label">电子邮箱</span>
                  <span class="value">{{ currentLawyer.email || '暂无' }}</span>
                </div>
              </div>
            </div>
          </template>
        </div>
        <template #footer>
          <el-button @click="lawyerDetailVisible = false">关闭</el-button>
          <el-button type="primary" @click="goToLawyerDetail">查看完整详情 →</el-button>
        </template>
      </el-dialog>

      <!-- 法律知识详情弹窗 -->
      <el-dialog
        v-model="knowledgeDetailVisible"
        title="法律知识详情"
        width="850px"
        top="5vh"
        class="knowledge-detail-dialog"
      >
        <div v-loading="loading.knowledgeDetail" class="knowledge-detail-content">
          <template v-if="currentKnowledge">
            <div class="detail-header">
              <h3 class="detail-title">{{ currentKnowledge.title }}</h3>
              <div class="detail-meta">
                <el-tag size="small" type="primary" effect="light">{{ currentKnowledge.category }}</el-tag>
                <span v-if="currentKnowledge.create_time" class="create-time">{{ currentKnowledge.create_time }}</span>
              </div>
            </div>
            <div class="detail-section">
              <h4 class="section-title">知识内容</h4>
              <div class="knowledge-full-content">{{ currentKnowledge.content }}</div>
            </div>
          </template>
        </div>
        <template #footer>
          <el-button @click="knowledgeDetailVisible = false">关闭</el-button>
          <el-button type="primary" @click="goToKnowledge">查看更多知识 →</el-button>
        </template>
      </el-dialog>
    </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, User, ChatDotRound, MapLocation, Star } from '@element-plus/icons-vue'
import request, { getFullUploadImg } from '@/api/request'

const router = useRouter()

const searchKeyword = ref('')
const caseDetailVisible = ref(false)
const currentCase = ref(null)
const lawyerDetailVisible = ref(false)
const currentLawyer = ref(null)
const knowledgeDetailVisible = ref(false)
const currentKnowledge = ref(null)

const loading = reactive({
  lawyer: false,
  case: false,
  knowledge: false,
  caseDetail: false,
  lawyerDetail: false,
  knowledgeDetail: false
})

const lawyerList = ref([])
const caseList = ref([])
const knowledgeList = ref([])

const hotCities = ['北京', '上海', '广州', '深圳', '天津', '杭州', '南京']
const hotKnowledge = ['合同纠纷', '劳动争议', '交通事故', '婚姻家庭', '继承纠纷', '侵权纠纷', '刑事辩护', '行政纠纷', '医疗纠纷', '知识产权纠纷']

const getFullImg = (path) => {
  return getFullUploadImg(path)
}

const handleSearch = () => {
  if (!searchKeyword.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  router.push({ path: '/case-search', query: { keyword: searchKeyword.value } })
}

const goLawyerList = () => {
  router.push('/lawyer/list')
}

const goLawyerListWithRegion = (region) => {
  router.push({ path: '/lawyer/list', query: { region } })
}

const goCaseSearch = () => {
  router.push('/case-search')
}

const goKnowledge = () => {
  router.push('/knowledge')
}

const goKnowledgeWithKeyword = (keyword) => {
  router.push({ path: '/knowledge', query: { category: keyword } })
}

const showConsultTip = () => {
  ElMessageBox.confirm('请登录后发起咨询', '提示', {
    confirmButtonText: '去登录',
    cancelButtonText: '取消',
    type: 'info',
    showClose: false
  }).then(() => {
    router.push('/login')
  }).catch(() => {})
}

const showCaseDetail = async (caseItem) => {
  caseDetailVisible.value = true
  loading.caseDetail = true
  try {
    const data = await request.get(`/case/detail/${caseItem.id}`)
    currentCase.value = data
  } catch (e) {
    console.error('获取判例详情失败', e)
  } finally {
    loading.caseDetail = false
  }
}

const showLawyerDetail = async (lawyerItem) => {
  lawyerDetailVisible.value = true
  loading.lawyerDetail = true
  currentLawyer.value = null
  try {
    const data = await request.get(`/lawyer/detail/${lawyerItem.id}`)
    currentLawyer.value = data
  } catch (e) {
    console.error('获取律师详情失败', e)
    ElMessage.error('获取律师详情失败')
  } finally {
    loading.lawyerDetail = false
  }
}

const goToLawyerDetail = () => {
  if (currentLawyer.value) {
    lawyerDetailVisible.value = false
    router.push(`/lawyer/detail/${currentLawyer.value.id}`)
  }
}

const showKnowledgeDetail = async (knowledgeItem) => {
  knowledgeDetailVisible.value = true
  loading.knowledgeDetail = true
  currentKnowledge.value = null
  try {
    const data = await request.get(`/case/knowledge/detail/${knowledgeItem.id}`)
    currentKnowledge.value = data
  } catch (e) {
    console.error('获取法律知识详情失败', e)
    ElMessage.error('获取法律知识详情失败')
  } finally {
    loading.knowledgeDetail = false
  }
}

const fetchLawyers = async () => {
  loading.lawyer = true
  try {
    const data = await request.get('/lawyer/list', { params: { page: 1, page_size: 6 } })
    lawyerList.value = data.list || []
  } catch (e) {
    console.error('获取律师列表失败', e)
  } finally {
    loading.lawyer = false
  }
}

const fetchCases = async () => {
  loading.case = true
  try {
    const data = await request.get('/case/search', { params: { page: 1, page_size: 10 } })
    caseList.value = data.list || []
  } catch (e) {
    console.error('获取判例列表失败', e)
  } finally {
    loading.case = false
  }
}

const fetchKnowledge = async () => {
  loading.knowledge = true
  try {
    const data = await request.get('/case/knowledge', { params: { page: 1, page_size: 5 } })
    knowledgeList.value = data.list || []
  } catch (e) {
    console.error('获取知识库失败', e)
  } finally {
    loading.knowledge = false
  }
}

onMounted(() => {
  fetchLawyers()
  fetchCases()
  fetchKnowledge()
})
</script>

<style scoped>
.guest-home {
  padding-bottom: 40px;
}

/* 主视觉横幅 */
.hero-banner {
  background: #ffffff;
  border-radius: 8px;
  padding: 60px 40px;
  margin-bottom: 24px;
  color: #165DFF;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.hero-content {
  position: relative;
  display: flex;
  justify-content: center;
}

.hero-text {
  text-align: center;
}

.hero-title {
  font-size: 32px;
  font-weight: 600;
  margin-bottom: 12px;
}

.hero-subtitle {
  font-size: 16px;
  color: #606266;
  margin: 0;
}

.hero-consult {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 16px 24px;
  background: #ecf2ff;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.hero-consult:hover {
  background: #dbe7ff;
}

.hero-consult-icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.hero-consult-text {
  font-size: 14px;
  color: #165DFF;
  font-weight: 500;
}

/* 搜索栏 */
.search-bar {
  margin-bottom: 24px;
}

.search-inner {
  display: flex;
  gap: 12px;
  align-items: center;
}

.search-input {
  flex: 1;
}

/* 功能卡片区 */
.feature-row {
  margin-bottom: 40px;
}

.feature-card {
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
  height: 100%;
  min-height: 320px;
  display: flex;
  flex-direction: column;
}

.feature-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

.feature-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.feature-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.feature-more {
  font-size: 12px;
  color: #165DFF;
}

.feature-body {
  flex: 1;
  overflow: hidden;
}

.skeleton-wrap {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 律师网格 */
.lawyer-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.lawyer-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px;
  border-radius: 6px;
  transition: background 0.2s;
}

.lawyer-item:hover {
  background: #f5f7fa;
}

.lawyer-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}

.lawyer-name {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.lawyer-field {
  font-size: 12px;
  color: #165DFF;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 判例列表迷你 */
.case-body {
  display: flex;
  flex-direction: column;
}

.case-list-mini {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.case-item-mini {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 6px 4px;
  border-radius: 4px;
  transition: background 0.2s;
}

.case-item-mini:hover {
  background: #f5f7fa;
}

.case-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #165DFF;
  margin-top: 8px;
  flex-shrink: 0;
}

.case-title-mini {
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 知识库迷你列表 */
.knowledge-list-mini {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.knowledge-item-mini {
  padding: 6px 4px;
  border-radius: 4px;
  transition: background 0.2s;
}

.knowledge-item-mini:hover {
  background: #f5f7fa;
}

.knowledge-title-mini {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.knowledge-desc-mini {
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 快速咨询卡片 */
.consult-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  background: linear-gradient(180deg, #f0f7ff 0%, #ffffff 100%);
}

.consult-icon-wrap {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: #ecf2ff;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 20px;
}

.consult-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.consult-desc {
  font-size: 13px;
  color: #909399;
  line-height: 1.6;
  margin-bottom: 24px;
}

.consult-btn {
  width: 120px;
}

/* 主内容区域 */
.main-content {
  margin-bottom: 40px;
}

.side-panel {
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  padding: 20px;
  height: 100%;
  min-height: 320px;
}

.location-section {
  display: flex;
  align-items: center;
  gap: 10px;
  padding-bottom: 20px;
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 20px;
}

.location-icon {
  flex-shrink: 0;
}

.location-text {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.location-btn {
  margin-left: auto;
  font-size: 12px;
  padding: 6px 12px;
  background: #165DFF;
  border-color: #165DFF;
}

.location-btn:hover {
  background: #0d47b3;
  border-color: #0d47b3;
}

.hot-section {
  margin-bottom: 20px;
}

.hot-section:last-child {
  margin-bottom: 0;
}

.hot-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px 0;
  padding-left: 8px;
  border-left: 3px solid #165DFF;
}

.hot-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.hot-tag {
  padding: 6px 12px;
  background: #f5f7fa;
  border-radius: 16px;
  font-size: 13px;
  color: #606266;
  cursor: pointer;
  transition: all 0.2s;
}

.hot-tag:hover {
  background: #ecf2ff;
  color: #165DFF;
}

/* 页脚 */
.footer {
  margin-top: 20px;
  padding-top: 30px;
  border-top: 1px solid #eaeaea;
}

.footer-content {
  text-align: center;
  margin-bottom: 20px;
}

.footer-info {
  max-width: 600px;
  margin: 0 auto;
}

.footer-logo {
  font-size: 16px;
  font-weight: 600;
  color: #165DFF;
  margin-bottom: 8px;
}

.footer-desc {
  font-size: 12px;
  color: #909399;
  line-height: 1.6;
  margin: 0;
}

.footer-copyright {
  text-align: center;
  padding-top: 16px;
  border-top: 1px solid #f0f0f0;
}

.footer-copyright p {
  font-size: 12px;
  color: #c0c4cc;
  margin: 0;
}

/* 判例详情弹窗 */
.case-detail-dialog :deep(.el-dialog__body) {
  max-height: 65vh;
  overflow-y: auto;
  padding: 20px;
}

.case-detail-content {
  min-height: 200px;
}

.detail-header {
  margin-bottom: 24px;
  padding-bottom: 16px;
  border-bottom: 1px solid #f0f0f0;
}

.detail-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 12px;
}

.detail-meta {
  display: flex;
  gap: 16px;
  align-items: center;
}

.case-number {
  font-size: 13px;
  color: #909399;
}

.detail-section {
  margin-bottom: 20px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 10px;
  padding-left: 8px;
  border-left: 3px solid #165DFF;
}

.section-content {
  font-size: 14px;
  color: #606266;
  line-height: 1.8;
  margin: 0;
}

.judgment-text {
  font-weight: 600;
  color: #303133;
}

/* 律师详情弹窗 */
.lawyer-detail-dialog :deep(.el-dialog__body) {
  max-height: 65vh;
  overflow-y: auto;
  padding: 20px;
}

.lawyer-detail-content {
  min-height: 200px;
}

.lawyer-profile-header {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 24px;
  padding-bottom: 20px;
  border-bottom: 1px solid #f0f0f0;
}

.lawyer-profile-info {
  flex: 1;
}

.lawyer-name-large {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 10px 0;
}

.lawyer-tags {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}

.lawyer-rating {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 14px;
  color: #f5a623;
  font-weight: 500;
}

.lawyer-firm {
  font-size: 14px;
  color: #606266;
  margin: 0;
}

.lawyer-stats {
  display: flex;
  gap: 0;
  margin-bottom: 24px;
  background: #f5f7fa;
  border-radius: 8px;
  padding: 16px 0;
}

.lawyer-stats .stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  border-right: 1px solid #e4e7ed;
}

.lawyer-stats .stat-item:last-child {
  border-right: none;
}

.lawyer-stats .stat-value {
  font-size: 22px;
  font-weight: 600;
  color: #165DFF;
}

.lawyer-stats .stat-label {
  font-size: 12px;
  color: #909399;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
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

/* 法律知识详情弹窗 */
.knowledge-detail-dialog :deep(.el-dialog__body) {
  max-height: 65vh;
  overflow-y: auto;
  padding: 20px;
}

.knowledge-detail-content {
  min-height: 200px;
}

.knowledge-full-content {
  font-size: 14px;
  line-height: 1.9;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-all;
}

.create-time {
  font-size: 12px;
  color: #909399;
  margin-left: 12px;
}

/* 通用卡片样式 */
.card {
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  padding: 20px;
}
</style>
