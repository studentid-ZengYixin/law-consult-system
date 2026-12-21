<template>
  <div class="lawyer-list-container">
      <!-- 页面标题区 -->
      <div class="page-header card">
        <div class="header-left">
          <div class="header-title">
            <span class="title-accent"></span>
            <h2 class="title-text">{{ userStore.isAdmin ? '律师管理' : '找律师' }}</h2>
          </div>
          <p class="header-subtitle">{{ userStore.isAdmin ? '平台律师信息维护、编辑、删除管理' : '浏览并选择专业律师' }}</p>
        </div>
        <div class="header-right"></div>
      </div>

      <!-- 搜索筛选栏 -->
      <div class="search-bar card">
        <el-row :gutter="20" align="middle">
          <el-col :span="4">
            <el-select v-model="region" placeholder="全部地区" clearable @change="handleFilterChange">
              <el-option
                v-for="city in regionOptions"
                :key="city"
                :label="city"
                :value="city"
              />
            </el-select>
          </el-col>
          <el-col :span="4">
            <el-select v-model="practiceField" placeholder="全部领域" clearable @change="handleFilterChange">
              <el-option
                v-for="field in practiceFields"
                :key="field"
                :label="field"
                :value="field"
              />
            </el-select>
          </el-col>
          <el-col :span="10">
            <el-input
              v-model="keyword"
              placeholder="搜索律师姓名、律所、专长"
              clearable
              @input="handleKeywordInput"
              @keyup.enter="handleSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </el-col>
          <el-col :span="6">
            <el-select v-model="sortType" placeholder="排序方式" @change="handleFilterChange">
              <el-option label="评分优先" value="rating" />
              <el-option label="执业年限优先" value="practice_years" />
            </el-select>
          </el-col>
        </el-row>
      </div>

      <!-- 律师列表 -->
      <div class="lawyer-grid" v-loading="loading">
        <!-- 骨架屏加载状态 -->
        <el-row :gutter="20" v-if="loading">
          <el-col v-for="i in 8" :key="i" :span="6">
            <div class="lawyer-card card skeleton-card">
              <el-skeleton :rows="6" animated />
            </div>
          </el-col>
        </el-row>

        <!-- 空状态 -->
        <el-empty v-else-if="lawyerList.length === 0" description="未找到符合条件的律师" />

        <!-- 律师卡片网格 -->
        <el-row :gutter="20" v-else>
          <el-col
            v-for="lawyer in lawyerList"
            :key="lawyer.id"
            :span="6"
          >
            <div class="lawyer-card card" @click="goToDetail(lawyer.id)">
              <!-- 头像和基本信息 -->
              <div class="lawyer-header">
                <el-avatar :size="64" :src="lawyer.avatar" fit="cover">
                  <el-icon :size="32"><UserFilled /></el-icon>
                </el-avatar>
                <div class="lawyer-info">
                  <h3 class="lawyer-name">{{ lawyer.real_name }}</h3>
                  <el-tag size="small" class="field-tag">{{ lawyer.practice_field }}</el-tag>
                </div>
              </div>

              <!-- 详细信息 -->
              <div class="lawyer-detail">
                <div class="detail-row">
                  <span class="detail-label">地区</span>
                  <span class="detail-value">{{ lawyer.region || '暂无' }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">律所</span>
                  <span class="detail-value">{{ lawyer.firm_name || '暂无' }}</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">执业年限</span>
                  <span class="detail-value">{{ lawyer.practice_years }}年</span>
                </div>
                <div class="detail-row">
                  <span class="detail-label">评分</span>
                  <div class="rating-wrapper">
                    <el-rate :model-value="lawyer.rating" disabled show-score size="small" />
                  </div>
                </div>
              </div>

              <!-- 简介摘要 -->
              <div class="lawyer-intro">
                {{ lawyer.introduction || '暂无个人简介' }}
              </div>
            </div>
          </el-col>
        </el-row>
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
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

// 筛选参数
const keyword = ref('')
const practiceField = ref('')
const region = ref('')
const sortType = ref('rating')
const page = ref(1)
const pageSize = ref(20)

// 列表数据
const loading = ref(false)
const lawyerList = ref([])
const practiceFields = ref([])
const regionOptions = ['北京', '上海', '广州', '深圳', '天津', '杭州', '南京', '南昌']
const total = ref(0)

// 防抖定时器
let debounceTimer = null

/**
 * 获取律师列表
 */
const fetchLawyerList = async () => {
  loading.value = true
  try {
    const data = await request.get('/lawyer/list', {
      params: {
        page: page.value,
        page_size: pageSize.value,
        keyword: keyword.value,
        practice_field: practiceField.value,
        region: region.value,
        sort: sortType.value
      }
    })
    lawyerList.value = data.list || []
    total.value = data.total || 0
  } catch (e) {
    console.error('获取律师列表失败', e)
    lawyerList.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/**
 * 获取执业领域列表
 */
const fetchPracticeFields = async () => {
  try {
    practiceFields.value = await request.get('/lawyer/fields')
  } catch (e) {
    console.error('获取执业领域失败', e)
    practiceFields.value = []
  }
}

/**
 * 搜索按钮点击处理
 */
const handleSearch = () => {
  page.value = 1
  fetchLawyerList()
}

/**
 * 关键词输入防抖处理（300ms）
 */
const handleKeywordInput = () => {
  if (debounceTimer) {
    clearTimeout(debounceTimer)
  }
  debounceTimer = setTimeout(() => {
    handleSearch()
  }, 300)
}

/**
 * 筛选条件变化处理
 */
const handleFilterChange = () => {
  handleSearch()
}

/**
 * 分页变化处理
 */
const handlePageChange = () => {
  // 滚动到页面顶部
  window.scrollTo({ top: 0, behavior: 'smooth' })
  fetchLawyerList()
}

/**
 * 跳转律师详情页
 */
const goToDetail = (id) => {
  router.push(`/lawyer/detail/${id}`)
}

// 页面挂载时加载数据
onMounted(() => {
  const urlRegion = route.query.region
  if (urlRegion && typeof urlRegion === 'string') {
    region.value = urlRegion.trim()
  }
  
  fetchLawyerList()
  fetchPracticeFields()
})

watch(() => route.query.region, (newRegion) => {
  if (newRegion && typeof newRegion === 'string') {
    region.value = newRegion.trim()
    page.value = 1
    fetchLawyerList()
  }
})
</script>

<style scoped>
.lawyer-list-container {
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

/* 搜索筛选栏 */
.search-bar {
  margin-bottom: 24px;
  padding: 20px;
}

/* 律师卡片网格 */
.lawyer-grid {
  margin-bottom: 24px;
}

.lawyer-card {
  padding: 20px;
  cursor: pointer;
  transition: all 0.3s;
  height: 100%;
}

.lawyer-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.12);
}

/* 骨架屏 */
.skeleton-card {
  min-height: 280px;
}

/* 律师头部信息 */
.lawyer-header {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.lawyer-info {
  flex: 1;
  min-width: 0;
}

.lawyer-name {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.field-tag {
  background: #e6f0ff;
  color: #165DFF;
  border: none;
}

/* 律师详细信息 */
.lawyer-detail {
  margin-bottom: 12px;
}

.detail-row {
  display: flex;
  align-items: center;
  font-size: 14px;
  margin-bottom: 6px;
}

.detail-label {
  color: #909399;
  width: 56px;
  flex-shrink: 0;
}

.detail-value {
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rating-wrapper {
  flex: 1;
}

/* 律师简介 */
.lawyer-intro {
  font-size: 12px;
  color: #606266;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}

/* 分页 */
.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}
</style>
