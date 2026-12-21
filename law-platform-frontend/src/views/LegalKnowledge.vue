<template>
  <div class="knowledge-container">
      <div class="page-header">
        <h2>法律知识智能检索</h2>
        <p class="header-desc">智能检索功能可识别法律专业术语，提供精准匹配和相关度排序结果</p>
      </div>

      <!-- 搜索筛选 -->
      <div class="search-bar card">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-input
              v-model="keyword"
              placeholder="请输入法律问题、条款关键词或案例描述，获取智能检索结果"
              clearable
              @keyup.enter="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
              <template #suffix>
                <el-icon class="smart-icon"><Cpu /></el-icon>
              </template>
            </el-input>
          </el-col>
          <el-col :span="6">
            <el-select v-model="category" placeholder="知识分类" clearable @change="handleSearch">
              <el-option v-for="cat in categories" :key="cat" :label="cat" :value="cat" />
            </el-select>
          </el-col>
          <el-col :span="6" class="search-actions">
            <el-button type="primary" @click="handleSearch">搜索</el-button>
            <el-button type="primary" v-if="userStore.isAdmin" @click="handleAdd">新增知识</el-button>
          </el-col>
        </el-row>
      </div>

      <!-- 知识列表 -->
      <div class="knowledge-list">
        <el-empty v-if="knowledgeList.length === 0" description="暂无搜索结果" />

        <div v-else class="knowledge-grid">
          <div v-for="item in knowledgeList" :key="item.id" class="knowledge-card card">
            <div class="card-header">
              <h3 v-html="highlightKeyword(item.title)"></h3>
              <el-tag size="small" type="success">{{ item.category }}</el-tag>
            </div>
            <p class="content" v-html="highlightKeyword(item.content_summary)"></p>
            <div class="card-footer">
              <span class="create-time">{{ item.create_time }}</span>
              <span class="view-detail" @click.stop="handleShowDetail(item)">查看详情 →</span>
              <div class="card-actions" v-if="userStore.isAdmin">
                <el-button size="small" type="primary" @click.stop="handleEdit(item)">修改</el-button>
                <el-button size="small" type="danger" @click.stop="handleDelete(item)">删除</el-button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div v-if="total > 0" class="pagination-wrapper">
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

      <!-- 知识详情弹窗 -->
      <el-dialog
        v-model="detailDialogVisible"
        :title="currentDetail?.title"
        width="800px"
        top="5vh"
        class="detail-dialog"
      >
        <div class="detail-content" v-loading="detailLoading">
          <template v-if="currentDetail">
            <div class="detail-header">
              <el-tag size="small" type="success">{{ currentDetail.category }}</el-tag>
              <span class="detail-time">{{ currentDetail.create_time }}</span>
            </div>
            <div class="detail-body">
              <p>{{ currentDetail.content }}</p>
            </div>
          </template>
        </div>
        <template #footer>
          <el-button @click="detailDialogVisible = false">关闭</el-button>
        </template>
      </el-dialog>

      <!-- 新增/编辑弹窗 -->
      <el-dialog
        v-model="formDialogVisible"
        :title="isEdit ? '编辑知识库' : '新增知识库'"
        width="600px"
        top="5vh"
      >
        <el-form :model="formData" label-width="100px">
          <el-form-item label="知识标题" required>
            <el-input v-model="formData.title" placeholder="请输入知识标题" />
          </el-form-item>
          <el-form-item label="知识分类" required>
            <el-select v-model="formData.category" placeholder="请选择分类">
              <el-option v-for="cat in categories" :key="cat" :label="cat" :value="cat" />
            </el-select>
          </el-form-item>
          <el-form-item label="正文内容" required>
            <el-input v-model="formData.content" type="textarea" :rows="6" placeholder="请输入正文内容" />
          </el-form-item>
          <el-form-item label="发布时间">
            <el-input :value="formData.create_time || formatTime(new Date())" disabled />
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="formDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSubmit">{{ isEdit ? '保存修改' : '确认新增' }}</el-button>
        </template>
      </el-dialog>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/store/user'
import { Search, Cpu } from '@element-plus/icons-vue'
import request from '@/api/request'

const userStore = useUserStore()
const keyword = ref('')
const category = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const knowledgeList = ref([])
const categories = ref([])
const route = useRoute()

const detailDialogVisible = ref(false)
const detailLoading = ref(false)
const currentDetail = ref(null)

const formDialogVisible = ref(false)
const isEdit = ref(false)
const formData = ref({
  id: null,
  title: '',
  category: '',
  content: '',
  create_time: ''
})

/**
 * 高亮搜索关键词（智能匹配）
 */
const highlightKeyword = (text) => {
  if (!text || !keyword.value) return text

  const kw = keyword.value.trim()
  if (!kw) return text

  const escapeHtml = (str) => {
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
  }

  const escapedText = escapeHtml(text)
  const escapedKeyword = escapeHtml(kw)

  // 方法1：先尝试完整匹配
  const fullRegex = new RegExp(`(${escapedKeyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi')
  if (fullRegex.test(escapedText)) {
    return escapedText.replace(fullRegex, '<span style="color: #f56c6c; font-weight: 600;">$1</span>')
  }

  // 方法2：提取关键词中所有2字以上的连续片段
  const matchFragments = []
  const minLen = 2

  for (let len = kw.length; len >= minLen; len--) {
    for (let i = 0; i <= kw.length - len; i++) {
      const fragment = kw.substring(i, i + len)
      const escapedFragment = escapeHtml(fragment)
      if (escapedText.toLowerCase().includes(escapedFragment.toLowerCase())) {
        matchFragments.push(escapedFragment)
      }
    }
  }

  if (matchFragments.length === 0) {
    for (let i = 0; i < kw.length; i++) {
      const ch = kw[i]
      const escapedCh = escapeHtml(ch)
      if (escapedText.toLowerCase().includes(escapedCh.toLowerCase())) {
        matchFragments.push(escapedCh)
      }
    }
  }

  if (matchFragments.length === 0) {
    return escapedText
  }

  matchFragments.sort((a, b) => b.length - a.length)

  let result = escapedText
  const placeholders = []

  for (let idx = 0; idx < matchFragments.length; idx++) {
    const fragment = matchFragments[idx]
    const placeholder = `__HIGHLIGHT_${idx}__`
    const regex = new RegExp(fragment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')

    let newResult = ''
    let lastIndex = 0
    let match
    const globalRegex = new RegExp(fragment.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')

    while ((match = globalRegex.exec(result)) !== null) {
      const beforeMatch = result.substring(lastIndex, match.index)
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

  for (const { placeholder, original } of placeholders) {
    const regex = new RegExp(placeholder, 'g')
    result = result.replace(regex, `<span style="color: #f56c6c; font-weight: 600;">${original}</span>`)
  }

  return result
}

const formatTime = (date) => {
  const d = new Date(date)
  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hours = String(d.getHours()).padStart(2, '0')
  const minutes = String(d.getMinutes()).padStart(2, '0')
  const seconds = String(d.getSeconds()).padStart(2, '0')
  return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`
}

const fetchKnowledgeList = async () => {
  try {
    const data = await request.get('/case/knowledge', {
      params: {
        keyword: keyword.value,
        category: category.value,
        page: page.value,
        page_size: pageSize.value
      }
    })
    knowledgeList.value = data.list
    total.value = data.total
  } catch (e) {
    console.error('获取知识库失败', e)
  }
}

const fetchCategories = async () => {
  categories.value = ['合同纠纷', '劳动争议', '交通事故', '婚姻家庭', '继承纠纷', '侵权纠纷', '知识产权纠纷', '行政纠纷', '医疗纠纷', '刑事辩护']
}

const handleSearch = () => {
  page.value = 1
  fetchKnowledgeList()
}

const handlePageChange = () => {
  fetchKnowledgeList()
}

const handleShowDetail = async (item) => {
  detailDialogVisible.value = true
  detailLoading.value = true
  currentDetail.value = null

  try {
    const data = await request.get(`/case/knowledge/detail/${item.id}`)
    currentDetail.value = data
  } catch (e) {
    ElMessage.error('获取详情失败')
    detailDialogVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

const handleAdd = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    title: '',
    category: '',
    content: '',
    create_time: ''
  }
  formDialogVisible.value = true
}

const handleEdit = (item) => {
  isEdit.value = true
  formData.value = {
    id: item.id,
    title: item.title,
    category: item.category,
    content: '',
    create_time: item.create_time
  }
  request.get(`/case/knowledge/detail/${item.id}`).then(data => {
    formData.value.content = data.content
  })
  formDialogVisible.value = true
}

const handleDelete = (item) => {
  ElMessageBox.confirm(
    '确定永久删除本条法律知识？删除数据无法恢复',
    '删除确认',
    {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await request.delete(`/case/knowledge/delete/${item.id}`)
      ElMessage.success('删除成功')
      fetchKnowledgeList()
    } catch (e) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {
    ElMessage.info('已取消删除')
  })
}

const handleSubmit = async () => {
  if (!formData.value.title.trim()) {
    ElMessage.warning('请输入知识标题')
    return
  }
  if (!formData.value.category) {
    ElMessage.warning('请选择知识分类')
    return
  }
  if (!formData.value.content.trim()) {
    ElMessage.warning('请输入正文内容')
    return
  }

  try {
    if (isEdit.value) {
      await request.put(`/case/knowledge/update/${formData.value.id}`, {
        title: formData.value.title.trim(),
        category: formData.value.category,
        content: formData.value.content.trim()
      })
      ElMessage.success('修改成功')
    } else {
      await request.post('/case/knowledge/add', {
        title: formData.value.title.trim(),
        category: formData.value.category,
        content: formData.value.content.trim()
      })
      ElMessage.success('新增成功')
    }
    formDialogVisible.value = false
    fetchKnowledgeList()
  } catch (e) {
    ElMessage.error(isEdit.value ? '修改失败' : '新增失败')
  }
}

onMounted(() => {
  const urlKeyword = route.query.keyword
  const urlCategory = route.query.category
  if (urlKeyword && typeof urlKeyword === 'string') {
    keyword.value = urlKeyword.trim()
  }
  if (urlCategory && typeof urlCategory === 'string') {
    category.value = urlCategory.trim()
  }
  fetchKnowledgeList()
  fetchCategories()
})
</script>

<style scoped>
.knowledge-container {
  padding: 0;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.header-desc {
  font-size: 14px;
  color: #909399;
  margin: 0;
}

.smart-icon {
  color: #165DFF;
  font-size: 16px;
}

.search-bar {
  margin-bottom: 24px;
}

.search-actions {
  display: flex;
  gap: 12px;
}

.knowledge-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 20px;
}

.knowledge-card {
  display: flex;
  flex-direction: column;
  padding: 20px;
  position: relative;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-right: 12px;
}

.content {
  flex: 1;
  font-size: 14px;
  color: #606266;
  line-height: 1.6;
  margin-bottom: 12px;
}

.card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.create-time {
  font-size: 12px;
  color: #909399;
}

.view-detail {
  font-size: 14px;
  color: #165DFF;
  cursor: pointer;
  transition: color 0.3s;
}

.view-detail:hover {
  color: #0d47a1;
}

.card-actions {
  display: flex;
  gap: 8px;
  margin-left: 12px;
}

.card-actions .el-button {
  padding: 4px 12px;
  font-size: 12px;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}

.detail-dialog :deep(.el-dialog__body) {
  max-height: 65vh;
  overflow-y: auto;
  padding: 20px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.detail-time {
  font-size: 12px;
  color: #909399;
}

.detail-body {
  font-size: 14px;
  color: #606266;
  line-height: 1.8;
  white-space: pre-wrap;
  word-break: break-word;
}

.detail-body p {
  margin: 0;
}
</style>