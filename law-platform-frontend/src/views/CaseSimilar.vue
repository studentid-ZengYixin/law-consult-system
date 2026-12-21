<template>
  <div class="similar-container">
    <!-- 页面标题区 -->
    <div class="page-header card">
      <div class="header-left">
        <div class="header-title">
          <span class="title-accent"></span>
          <h2 class="title-text">案情相似判例匹配</h2>
        </div>
        <p class="header-subtitle">粘贴您的案情描述，系统将自动匹配最相似的过往判例，为您提供参考</p>
      </div>
      <div class="header-right">
        <el-button @click="goBack">返回判例检索</el-button>
      </div>
    </div>

    <!-- 输入区域 -->
    <div class="input-section card">
      <div class="input-card">
        <div class="card-header">
          <h3>案情描述</h3>
          <el-icon class="smart-icon"><Cpu /></el-icon>
        </div>
        <p class="card-tip">本功能基于完整案情文本做语义相似度计算，匹配结果展示相似度百分比</p>
        
        <el-input
          v-model="similarContent"
          type="textarea"
          :rows="5"
          placeholder="请描述案件情况、争议焦点..."
          class="case-textarea"
        />

        <div class="input-footer">
          <div class="input-options">
            <div class="option-item">
              <span class="option-label">限定案件类型（可选）</span>
              <el-select v-model="similarCaseType" placeholder="全部类型" clearable size="default" class="option-select">
                <el-option v-for="type in caseTypes" :key="type" :label="type" :value="type" />
              </el-select>
            </div>
            <div class="option-item">
              <span class="option-label">匹配展示条数</span>
              <el-select v-model="similarTopN" size="default" class="option-select">
                <el-option :label="5 + '条'" :value="5" />
                <el-option :label="10 + '条'" :value="10" />
                <el-option :label="20 + '条'" :value="20" />
                <el-option :label="50 + '条'" :value="50" />
              </el-select>
            </div>
          </div>

          <el-button type="primary" class="match-btn" @click="handleSimilarMatch" :loading="similarLoading">
            开始智能匹配
          </el-button>
        </div>
      </div>
    </div>

    <!-- 匹配结果区域 -->
    <div class="result-section" v-if="similarSearched">
      <div class="result-header card">
        <h3 class="result-title">
          匹配结果
          <span class="result-count">（共 {{ similarResults.length }} 条，按相似度排序）</span>
        </h3>
      </div>

      <div class="result-list" v-loading="similarLoading">
        <el-empty v-if="similarResults.length === 0 && !similarLoading" description="暂无匹配结果" />

        <div
          v-else
          v-for="item in similarResults"
          :key="item.id"
          class="result-card card"
          @click="handleShowDetail(item)"
        >
          <div class="card-row">
            <h3 class="case-title">{{ item.title }}</h3>
            <div
              class="similarity-tag"
              :style="{ background: getSimilarityColor(item.similarity_score) }"
              v-if="item.similarity_score !== null"
            >
              相似度 {{ formatSimilarity(item.similarity_score) }}%
            </div>
          </div>

          <div class="card-meta">
            <span class="meta-item">{{ item.case_number }}</span>
            <span class="meta-divider">|</span>
            <span class="meta-item">{{ item.court || '未知法院' }}</span>
            <span class="meta-divider">|</span>
            <span class="meta-item">{{ item.judgment_date }}</span>
            <el-tag size="small" class="type-tag">{{ item.case_type }}</el-tag>
          </div>

          <div class="card-content">
            <p class="content-text">{{ item.facts_summary }}</p>
            <span class="detail-link" @click.stop="handleShowDetail(item)">查看详情 →</span>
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
    </div>

    <!-- 判例详情弹窗 -->
    <el-dialog
      v-model="detailDialogVisible"
      :title="currentDetail?.title"
      width="900px"
      top="5vh"
      class="detail-dialog"
    >
      <div class="detail-content" v-if="currentDetail" v-loading="detailLoading">
        <div class="detail-meta">
          <span class="meta-item">案号：{{ currentDetail.case_number }}</span>
          <span class="meta-item">案件类型：{{ currentDetail.case_type }}</span>
          <span class="meta-item">审理法院：{{ currentDetail.court || '未知' }}</span>
          <span class="meta-item">判决日期：{{ currentDetail.judgment_date }}</span>
        </div>

        <el-divider />

        <div class="detail-section">
          <h4 class="section-title">案情事实</h4>
          <div class="section-content facts-content">{{ currentDetail.facts }}</div>
        </div>

        <div class="detail-section">
          <h4 class="section-title">判决结果</h4>
          <div class="section-content judgment-content">{{ currentDetail.judgment }}</div>
        </div>

        <div class="detail-section" v-if="currentDetail.legal_basis">
          <h4 class="section-title">法律依据</h4>
          <div class="section-content legal-content">{{ currentDetail.legal_basis }}</div>
        </div>
      </div>

      <template #footer>
        <el-button @click="detailDialogVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Cpu } from '@element-plus/icons-vue'
import request from '@/api/request'

const router = useRouter()
const route = useRoute()

// 状态
const similarContent = ref('')
const similarCaseType = ref('')
const similarTopN = ref(10)
const similarResults = ref([])
const similarLoading = ref(false)
const similarSearched = ref(false)
const caseTypes = ref([])
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

/**
 * 格式化相似度：兜底截断到 0-100 区间
 */
const formatSimilarity = (score) => {
  if (score === null || score === undefined) return 0
  const s = Number(score)
  if (isNaN(s)) return 0
  if (s > 100) return 100
  if (s < 0) return 0
  return Math.round(s)
}

/**
 * 根据相似度返回渐变颜色
 */
const getSimilarityColor = (score) => {
  if (score === null || score === undefined) return '#165DFF'
  const percent = formatSimilarity(score)
  if (percent >= 80) return 'linear-gradient(135deg, #165DFF, #3b82f6)'
  if (percent >= 60) return 'linear-gradient(135deg, #3b82f6, #60a5fa)'
  if (percent >= 40) return 'linear-gradient(135deg, #60a5fa, #93c5fd)'
  return 'linear-gradient(135deg, #93c5fd, #bfdbfe)'
}

/**
 * 获取案件类型列表
 */
const fetchCaseTypes = async () => {
  try {
    caseTypes.value = await request.get('/case/types')
  } catch (e) {
    console.error('获取案件类型失败', e)
    caseTypes.value = []
  }
}

/**
 * 相似判例匹配
 */
const handleSimilarMatch = async () => {
  if (!similarContent.value.trim()) {
    ElMessage.warning('请输入案情描述')
    return
  }

  similarLoading.value = true
  similarSearched.value = true

  try {
    const data = await request.post('/case/similar', {
      content: similarContent.value,
      case_type: similarCaseType.value || undefined,
      top_n: similarTopN.value
    })
    similarResults.value = data || []
    total.value = similarResults.value.length
  } catch (e) {
    console.error('匹配失败', e)
    similarResults.value = []
    total.value = 0
    ElMessage.error('匹配失败，请稍后重试')
  } finally {
    similarLoading.value = false
  }
}

/**
 * 查看详情
 */
const handleShowDetail = async (item) => {
  detailDialogVisible.value = true
  detailLoading.value = true
  currentDetail.value = null

  try {
    currentDetail.value = await request.get(`/case/detail/${item.id}`)
  } catch (e) {
    ElMessage.error('获取详情失败')
    detailDialogVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

/**
 * 返回判例检索页
 */
const goBack = () => {
  router.push('/case-search')
}

/**
 * 分页变化
 */
const handlePageChange = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// 监听URL参数变化
watch(() => route.query.content, (newContent) => {
  if (newContent) {
    similarContent.value = decodeURIComponent(newContent)
  }
})

onMounted(() => {
  fetchCaseTypes()
  
  const urlContent = route.query.content
  if (urlContent) {
    try {
      similarContent.value = decodeURIComponent(urlContent)
    } catch (e) {
      console.error('URL解码失败', e)
    }
  }
  
  const urlType = route.query.case_type
  if (urlType) {
    similarCaseType.value = urlType
  }
})
</script>

<style scoped>
.similar-container {
  padding: 0;
}

/* 页面标题区 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 24px;
  margin-bottom: 20px;
}

.header-left {
  display: flex;
  flex-direction: column;
}

.header-title {
  display: flex;
  align-items: center;
  margin-bottom: 4px;
}

.title-accent {
  width: 4px;
  height: 24px;
  background: #165DFF;
  border-radius: 2px;
  margin-right: 12px;
}

.title-text {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.header-subtitle {
  font-size: 14px;
  color: #909399;
  margin: 0 0 0 16px;
}

.header-right {
  flex-shrink: 0;
}

/* 输入区域 */
.input-section {
  margin-bottom: 20px;
}

.input-card {
  padding: 20px;
}

.input-card .card-header {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
}

.input-card .card-header h3 {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.smart-icon {
  color: #165DFF;
  font-size: 16px;
  margin-left: 6px;
}

.card-tip {
  font-size: 12px;
  color: #909399;
  margin: 0 0 12px 0;
  line-height: 1.5;
}

.case-textarea {
  font-size: 13px;
  resize: vertical;
  margin-bottom: 12px;
}

.input-footer {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
}

.input-options {
  display: flex;
  gap: 20px;
}

.option-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.option-label {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
}

.option-select {
  width: 160px;
}

.match-btn {
  width: auto;
  min-width: 140px;
  height: 36px;
  font-size: 14px;
  padding: 0 24px;
}

/* 结果区域 */
.result-section {
  margin-top: 24px;
}

.result-header {
  padding: 16px 20px;
  margin-bottom: 16px;
}

.result-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.result-count {
  font-size: 14px;
  font-weight: 400;
  color: #909399;
  margin-left: 8px;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.result-card {
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
}

.result-card:hover {
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.1);
}

.card-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.case-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0;
  flex: 1;
  margin-right: 12px;
}

.similarity-tag {
  padding: 4px 12px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
  color: #ffffff;
  white-space: nowrap;
}

.card-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  font-size: 12px;
  color: #909399;
}

.meta-divider {
  color: #dcdfe6;
}

.type-tag {
  margin-left: auto;
  background: #e6f0ff;
  color: #165DFF;
  border: none;
}

.card-content {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
}

.content-text {
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  margin: 0;
  flex: 1;
}

.detail-link {
  font-size: 14px;
  color: #165DFF;
  white-space: nowrap;
  cursor: pointer;
}

.detail-link:hover {
  text-decoration: underline;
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

.detail-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 14px;
  color: #606266;
}

.detail-meta .meta-item {
  flex-shrink: 0;
}

.detail-section {
  margin-bottom: 24px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #165DFF;
  margin: 0 0 12px 0;
  padding-left: 12px;
  border-left: 3px solid #165DFF;
}

.section-content {
  font-size: 14px;
  color: #606266;
  line-height: 1.8;
  padding: 0 12px;
  white-space: pre-wrap;
  word-break: break-word;
}

.facts-content {
  background: #f9fafb;
  padding: 16px;
  border-radius: 8px;
}

.judgment-content {
  font-weight: 500;
}

.legal-content {
  background: #f0f7ff;
  padding: 16px;
  border-radius: 8px;
  color: #165DFF;
}
</style>