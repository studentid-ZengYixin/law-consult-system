<template>
  <div class="case-search-container">
      <!-- 顶部通栏搜索区 -->
      <div class="search-banner card">
        <div class="banner-content">
          <div class="banner-header">
            <span class="header-accent"></span>
            <h1 class="banner-title">法律判例智能检索</h1>
          </div>
          <p class="banner-subtitle">支持关键词全文检索、案情描述智能匹配相似判例</p>

          <div class="search-box">
            <el-input
              v-model="searchKeyword"
              placeholder="请输入关键词、案情要点进行检索"
              size="large"
              class="search-input"
              @keyup.enter="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
            <el-button type="primary" size="large" class="search-btn" @click="handleSearch">
              搜索
            </el-button>
          </div>

          <div class="quick-tags">
            <span class="tags-label">热门案由：</span>
            <el-tag
              v-for="tag in quickTags"
              :key="tag"
              class="quick-tag"
              @click="handleQuickTagClick(tag)"
            >
              {{ tag }}
            </el-tag>
          </div>
        </div>
      </div>

      <!-- 筛选工具栏 -->
      <div class="filter-bar card">
        <div class="filter-left">
          <el-select v-model="caseTypeFilter" placeholder="全部案件类型" clearable @change="handleFilterChange">
            <el-option v-for="type in caseTypes" :key="type" :label="type" :value="type" />
          </el-select>
        </div>
        <div class="filter-right">
          <span class="result-count">共找到 {{ total }} 条相关判例</span>
        </div>
      </div>

      <!-- 结果列表区 -->
      <div class="result-list" v-loading="loading">
        <!-- 骨架屏 -->
        <template v-if="loading">
          <div v-for="i in 5" :key="i" class="result-card card skeleton-card">
            <el-skeleton :rows="4" animated />
          </div>
        </template>

        <!-- 空状态 -->
        <el-empty v-else-if="caseList.length === 0" description="未找到相关判例，请尝试更换关键词或调整筛选条件" />

        <!-- 结果列表 -->
        <div
          v-else
          v-for="item in caseList"
          :key="item.id"
          class="result-card card"
          @click="handleShowDetail(item)"
        >
          <div class="card-row">
            <h3 class="case-title" v-html="highlightKeyword(item.title)"></h3>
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
            <p class="content-text" v-html="highlightKeyword(item.facts_summary)"></p>
            <span class="detail-link" @click.stop="handleShowDetail(item)">查看详情</span>
          </div>

          <!-- 管理员专属编辑/删除按钮 -->
          <div class="admin-actions" v-if="userStore.isAdmin">
            <el-button type="primary" size="small" class="edit-btn" @click="handleEdit(item, $event)">
              修改
            </el-button>
            <el-button type="danger" size="small" class="delete-btn" @click="handleDelete(item, $event)">
              删除
            </el-button>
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

      <!-- 相似判例匹配悬浮按钮 -->
      <div class="similar-btn-float" @click="goToSimilarPage()">
        <el-icon><MagicStick /></el-icon>
        <span>相似匹配</span>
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
          <el-button @click="handleSimilarFromDetail">查看相似判例</el-button>
          <el-button @click="detailDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 管理员编辑弹窗 -->
      <el-dialog
        v-model="editDialogVisible"
        title="编辑判例"
        width="800px"
        top="5vh"
        class="edit-dialog"
      >
        <el-form :model="editForm" label-width="100px" v-loading="editLoading">
          <el-form-item label="案件标题">
            <el-input v-model="editForm.title" placeholder="请输入案件标题" />
          </el-form-item>
          <el-form-item label="案号">
            <el-input v-model="editForm.case_number" placeholder="请输入案号" />
          </el-form-item>
          <el-form-item label="案件类型">
            <el-select v-model="editForm.case_type" placeholder="请选择案件类型" style="width: 100%">
              <el-option v-for="type in caseTypes" :key="type" :label="type" :value="type" />
            </el-select>
          </el-form-item>
          <el-form-item label="审理法院">
            <el-input v-model="editForm.court" placeholder="请输入审理法院" />
          </el-form-item>
          <el-form-item label="判决日期">
            <el-date-picker
              v-model="editForm.judgment_date"
              type="date"
              placeholder="请选择判决日期"
              value-format="YYYY-MM-DD"
              style="width: 100%"
            />
          </el-form-item>
          <el-form-item label="案情事实">
            <el-input
              v-model="editForm.facts"
              type="textarea"
              :rows="6"
              placeholder="请输入案情事实"
            />
          </el-form-item>
          <el-form-item label="判决结果">
            <el-input
              v-model="editForm.judgment"
              type="textarea"
              :rows="6"
              placeholder="请输入判决结果"
            />
          </el-form-item>
          <el-form-item label="法律依据">
            <el-input
              v-model="editForm.legal_basis"
              type="textarea"
              :rows="4"
              placeholder="请输入法律依据（可选）"
            />
          </el-form-item>
        </el-form>

        <template #footer>
          <el-button @click="editDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSaveEdit" :loading="editLoading">确认保存</el-button>
        </template>
      </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'
import { useUserStore } from '@/store/user'

// ========== 用户角色判断 ==========
const userStore = useUserStore()
const route = useRoute()
const router = useRouter()

// ========== 状态 ==========
const searchKeyword = ref('')
const caseTypeFilter = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const caseList = ref([])
const caseTypes = ref([])
const loading = ref(false)

/**
 * 高亮搜索关键词（智能匹配）
 * 将文本中与搜索关键词有重叠的字符都标红
 * 例如：搜索"孤子女共同分割"，文本中有"与子女共同分割"，则"子女共同分割"会被标红
 */
const highlightKeyword = (text) => {
  if (!text || !searchKeyword.value) return text
  
  const keyword = searchKeyword.value.trim()
  if (!keyword) return text
  
  // 转义HTML特殊字符，防止XSS
  const escapeHtml = (str) => {
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
  }
  
  const escapedText = escapeHtml(text)
  const escapedKeyword = escapeHtml(keyword)
  
  // 方法1：先尝试完整匹配（不区分大小写）
  const fullRegex = new RegExp(`(${escapedKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi')
  if (fullRegex.test(escapedText)) {
    return escapedText.replace(fullRegex, '<span style="color: #f56c6c; font-weight: 600;">$1</span>')
  }
  
  // 方法2：提取关键词中所有2字以上的连续片段，找出在文本中出现的片段
  // 从长到短匹配，优先标红更长的匹配
  const matchFragments = []
  const minLen = 2  // 最少匹配2个字
  
  for (let len = keyword.length; len >= minLen; len--) {
    for (let i = 0; i <= keyword.length - len; i++) {
      const fragment = keyword.substring(i, i + len)
      const escapedFragment = escapeHtml(fragment)
      // 检查这个片段是否在文本中出现
      if (escapedText.toLowerCase().includes(escapedFragment.toLowerCase())) {
        matchFragments.push(escapedFragment)
      }
    }
  }
  
  // 如果没有找到任何2字以上的匹配，尝试单字匹配
  if (matchFragments.length === 0) {
    for (let i = 0; i < keyword.length; i++) {
      const ch = keyword[i]
      const escapedCh = escapeHtml(ch)
      if (escapedText.toLowerCase().includes(escapedCh.toLowerCase())) {
        matchFragments.push(escapedCh)
      }
    }
  }
  
  if (matchFragments.length === 0) {
    return escapedText
  }
  
  // 对匹配片段按长度从长到短排序，优先替换长的
  matchFragments.sort((a, b) => b.length - a.length)
  
  // 使用占位符替换法，避免重复替换
  // 先用占位符标记所有匹配位置，最后统一替换
  let result = escapedText
  const placeholders = []
  
  for (let idx = 0; idx < matchFragments.length; idx++) {
    const fragment = matchFragments[idx]
    const placeholder = `__HIGHLIGHT_${idx}__`
    const regex = new RegExp(`(${fragment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi')
    
    // 只替换还没被标记的部分
    let newResult = ''
    let lastIndex = 0
    let match
    const globalRegex = new RegExp(fragment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')
    
    while ((match = globalRegex.exec(result)) !== null) {
      // 检查这个匹配位置是否已经被占位符覆盖
      const beforeMatch = result.substring(lastIndex, match.index)
      // 如果前面的文本包含占位符，说明这个位置已经被标记过了
      if (beforeMatch.includes('__HIGHLIGHT_')) {
        newResult += result.substring(lastIndex, match.index + fragment.length)
      } else {
        newResult += beforeMatch + placeholder
        placeholders.push({ placeholder, original: fragment })
      }
      lastIndex = match.index + fragment.length
    }
    newResult += result.substring(lastIndex)
    result = newResult
  }
  
  // 将占位符替换为带样式的span
  for (const { placeholder, original } of placeholders) {
    const regex = new RegExp(placeholder, 'g')
    result = result.replace(regex, `<span style="color: #f56c6c; font-weight: 600;">${original}</span>`)
  }
  
  return result
}

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

// ========== 管理员编辑/删除功能状态 ==========
const editDialogVisible = ref(false)
const editLoading = ref(false)
const editForm = ref({
  id: null,
  title: '',
  case_number: '',
  case_type: '',
  court: '',
  judgment_date: '',
  facts: '',
  judgment: '',
  legal_basis: ''
})

let debounceTimer = null

// 热门标签
const quickTags = ['合同纠纷', '劳动争议', '交通事故', '婚姻家庭', '继承纠纷', '侵权纠纷', '知识产权纠纷', '行政纠纷', '医疗纠纷', '刑事辩护']

// ========== 方法 ==========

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
 * 搜索判例
 */
const fetchCaseList = async () => {
  loading.value = true
  try {
    const data = await request.get('/case/search', {
      params: {
        keyword: searchKeyword.value,
        case_type: caseTypeFilter.value,
        page: page.value,
        page_size: pageSize.value
      }
    })
    caseList.value = data.list || []
    total.value = data.total || 0
  } catch (e) {
    console.error('搜索失败', e)
    caseList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/**
 * 搜索（重置页码）
 */
const handleSearch = () => {
  page.value = 1
  fetchCaseList()
}

/**
 * 关键词输入防抖
 */
const handleKeywordInput = () => {
  if (debounceTimer) clearTimeout(debounceTimer)
  debounceTimer = setTimeout(() => {
    handleSearch()
  }, 300)
}

/**
 * 筛选变化（重置页码）
 */
const handleFilterChange = () => {
  page.value = 1
  fetchCaseList()
}

/**
 * 分页变化
 */
const handlePageChange = () => {
  window.scrollTo({ top: 0, behavior: 'smooth' })
  fetchCaseList()
}

/**
 * 快捷标签点击
 */
const handleQuickTagClick = (tag) => {
  caseTypeFilter.value = tag
  searchKeyword.value = ''
  handleSearch()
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
 * 跳转到相似匹配页面
 */
const goToSimilarPage = () => {
  router.push('/case-similar')
}

/**
 * 从详情页发起相似匹配
 */
const handleSimilarFromDetail = () => {
  if (!currentDetail.value) return
  const content = encodeURIComponent(currentDetail.value.facts)
  detailDialogVisible.value = false
  router.push({
    path: '/case-similar',
    query: { content }
  })
}

// ========== 管理员编辑/删除功能方法 ==========

/**
 * 点击修改按钮 - 打开编辑弹窗
 */
const handleEdit = async (item, event) => {
  event.stopPropagation() // 阻止冒泡，避免触发卡片点击

  editLoading.value = true
  editDialogVisible.value = true

  try {
    // 获取完整详情数据
    const detail = await request.get(`/case/detail/${item.id}`)
    editForm.value = {
      id: detail.id,
      title: detail.title,
      case_number: detail.case_number,
      case_type: detail.case_type,
      court: detail.court || '',
      judgment_date: detail.judgment_date || '',
      facts: detail.facts || '',
      judgment: detail.judgment || '',
      legal_basis: detail.legal_basis || ''
    }
  } catch (e) {
    ElMessage.error('获取案例详情失败')
    editDialogVisible.value = false
  } finally {
    editLoading.value = false
  }
}

/**
 * 保存编辑 - 调用后端更新接口
 */
const handleSaveEdit = async () => {
  editLoading.value = true

  try {
    await request.put('/case/update', editForm.value)
    ElMessage.success('案例修改成功')
    editDialogVisible.value = false
    // 刷新列表
    fetchCaseList()
  } catch (e) {
    ElMessage.error(e.msg || '修改失败')
  } finally {
    editLoading.value = false
  }
}

/**
 * 点击删除按钮 - 弹出确认框
 */
const handleDelete = (item, event) => {
  event.stopPropagation() // 阻止冒泡

  ElMessageBox.confirm(
    '确定要永久删除该判例数据？删除后无法恢复',
    '删除确认',
    {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning',
      confirmButtonClass: 'el-button--danger'
    }
  ).then(async () => {
    try {
      await request.delete(`/case/delete/${item.id}`)
      ElMessage.success('删除成功')
      // 刷新列表
      fetchCaseList()
    } catch (e) {
      ElMessage.error(e.msg || '删除失败')
    }
  }).catch(() => {
    // 用户点击取消，不做任何操作
  })
}

// ========== 生命周期 ==========
onMounted(() => {
  fetchCaseTypes()
  
  const keyword = route.query.keyword
  if (keyword && typeof keyword === 'string') {
    searchKeyword.value = keyword.trim()
  }
  
  fetchCaseList()
})

// 监听URL参数变化，支持从guest-home多次搜索
watch(() => route.query.keyword, (newKeyword) => {
  if (newKeyword && typeof newKeyword === 'string') {
    searchKeyword.value = newKeyword.trim()
    page.value = 1
    fetchCaseList()
  }
})
</script>

<style scoped>
.case-search-container {
  padding: 0;
}

/* 顶部通栏搜索区 */
.search-banner {
  padding: 32px;
  margin-bottom: 20px;
}

.banner-content {
  max-width: 900px;
  margin: 0 auto;
}

.banner-header {
  display: flex;
  align-items: center;
  margin-bottom: 12px;
}

.header-accent {
  width: 4px;
  height: 24px;
  background: #165DFF;
  border-radius: 2px;
  margin-right: 12px;
}

.banner-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
  margin: 0;
}

.banner-subtitle {
  font-size: 14px;
  color: #909399;
  margin: 0 0 24px 16px;
}

.search-box {
  display: flex;
  gap: 12px;
  max-width: 800px;
  margin: 0 auto 20px;
}

.search-input {
  flex: 1;
}

.search-input :deep(.el-input__wrapper) {
  border-radius: 24px;
  padding-left: 16px;
}

.search-btn {
  border-radius: 24px;
  width: 100px;
}

.quick-tags {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
}

.tags-label {
  font-size: 12px;
  color: #909399;
}

.quick-tag {
  cursor: pointer;
  background: #f0f7ff;
  color: #165DFF;
  border: none;
}

.quick-tag:hover {
  background: #e6f0ff;
}

/* 筛选工具栏 */
.filter-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  margin-bottom: 20px;
}

.filter-left {
  display: flex;
  gap: 12px;
}

.result-count {
  font-size: 14px;
  color: #909399;
}

/* 结果列表 */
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

.skeleton-card {
  min-height: 150px;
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

/* 相似匹配悬浮按钮 */
.similar-btn-float {
  position: fixed;
  right: 24px;
  bottom: 80px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, #165DFF, #3b82f6);
  border-radius: 50%;
  color: #ffffff;
  cursor: pointer;
  box-shadow: 0 4px 16px rgba(22, 93, 255, 0.3);
  transition: all 0.3s;
  z-index: 100;
}

.similar-btn-float:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 24px rgba(22, 93, 255, 0.4);
}

.similar-btn-float .el-icon {
  font-size: 24px;
  margin-bottom: 4px;
}

.similar-btn-float span {
  font-size: 10px;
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

/* 管理员编辑/删除按钮 */
.admin-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 16px;
  padding-top: 12px;
  border-top: 1px solid #f0f0f0;
}

.edit-btn {
  background: #165DFF;
  border-color: #165DFF;
  border-radius: 6px;
  color: #ffffff;
  font-size: 13px;
  padding: 6px 16px;
}

.edit-btn:hover {
  background: #4080ff;
  border-color: #4080ff;
}

.delete-btn {
  background: #f56c6c;
  border-color: #f56c6c;
  border-radius: 6px;
  color: #ffffff;
  font-size: 13px;
  padding: 6px 16px;
}

.delete-btn:hover {
  background: #f78989;
  border-color: #f78989;
}

/* 编辑弹窗样式 */
.edit-dialog :deep(.el-dialog__body) {
  max-height: 70vh;
  overflow-y: auto;
}

.edit-dialog :deep(.el-form-item__label) {
  font-weight: 500;
}
</style>
