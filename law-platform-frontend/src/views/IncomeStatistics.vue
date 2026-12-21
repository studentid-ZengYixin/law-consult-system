<template>
  <div class="income-container">
    <div class="page-header card">
      <div class="header-left">
        <h2>收益统计</h2>
        <p class="page-desc">查看已办结案件累计收入，实时掌握收益动态</p>
      </div>
      <div class="header-right">
        <el-radio-group v-model="timeRange" @change="handleTimeRangeChange" size="default">
          <el-radio-button value="month">本月</el-radio-button>
          <el-radio-button value="quarter">本季度</el-radio-button>
          <el-radio-button value="year">本年</el-radio-button>
          <el-radio-button value="all">全部</el-radio-button>
        </el-radio-group>
        <el-button type="primary" @click="fetchIncomeData" style="margin-left: 12px;">
          <el-icon style="margin-right: 4px;"><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <div class="stats-cards" v-loading="loading">
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="stat-card total">
            <div class="stat-icon-wrap">
              <el-icon :size="36" color="#165DFF"><Money /></el-icon>
            </div>
            <div class="stat-info">
              <span class="stat-label">累计总收益</span>
              <span class="stat-value">¥{{ formatAmount(incomeData.total_income) }}</span>
            </div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="stat-card month">
            <div class="stat-icon-wrap" style="background: #e6f7ff;">
              <el-icon :size="36" color="#1890ff"><Wallet /></el-icon>
            </div>
            <div class="stat-info">
              <span class="stat-label">本月收益</span>
              <span class="stat-value">¥{{ formatAmount(incomeData.month_income) }}</span>
            </div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="stat-card year">
            <div class="stat-icon-wrap" style="background: #f0f9e6;">
              <el-icon :size="36" color="#52c41a"><TrendCharts /></el-icon>
            </div>
            <div class="stat-info">
              <span class="stat-label">本年收益</span>
              <span class="stat-value">¥{{ formatAmount(incomeData.year_income) }}</span>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>

    <div class="chart-card card">
      <div class="card-title">
        <h3>月度收益趋势</h3>
        <span class="card-subtitle">近12个月收益变化</span>
      </div>
      <div ref="chartRef" class="chart-container"></div>
    </div>

    <div class="case-list-card card">
      <div class="card-title">
        <h3>已办结案件明细</h3>
        <span class="card-subtitle">共 {{ filteredCaseList.length }} 件案件</span>
      </div>
      <el-table
        :data="filteredCaseList"
        v-loading="loading"
        stripe
        style="width: 100%"
      >
        <el-table-column prop="title" label="案件名称" min-width="200">
          <template #default="{ row }">
            <span class="case-title-text" @click="handleViewDetail(row)">{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column label="委托人" width="180">
          <template #default="{ row }">
            <div class="user-cell">
              <el-avatar :size="28" :src="row.user_info?.avatar">
                <el-icon :size="14"><UserFilled /></el-icon>
              </el-avatar>
              <span class="username">{{ row.user_info?.username || '-' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="amount" label="案件收入" width="160">
          <template #default="{ row }">
            <span class="amount-text">¥{{ formatAmount(row.amount) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="complete_time" label="办结时间" width="200" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleViewDetail(row)">查看详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="filteredCaseList.length === 0 && !loading" description="暂无已办结案件" />
    </div>

    <el-dialog v-model="detailDialogVisible" title="案件详情" width="700px" top="5vh">
      <div class="detail-content" v-if="currentDetail" v-loading="detailLoading">
        <div class="detail-header">
          <h2 class="detail-title">{{ currentDetail.title }}</h2>
          <el-tag type="success" effect="light" size="large">已办结</el-tag>
        </div>
        <div class="detail-section">
          <h4 class="section-title">双方信息</h4>
          <div class="parties-detail">
            <div class="party-card">
              <el-avatar :size="44" :src="currentDetail.user_info?.avatar">
                <el-icon :size="22"><UserFilled /></el-icon>
              </el-avatar>
              <div class="party-info">
                <span class="party-name">{{ currentDetail.user_info?.username }}</span>
                <el-tag size="small" type="success">委托方</el-tag>
              </div>
            </div>
            <span class="arrow">→</span>
            <div class="party-card">
              <el-avatar :size="44" :src="currentDetail.lawyer_info?.avatar">
                <el-icon :size="22"><UserFilled /></el-icon>
              </el-avatar>
              <div class="party-info">
                <span class="party-name">{{ currentDetail.lawyer_info?.real_name }}</span>
                <el-tag size="small">律师</el-tag>
              </div>
            </div>
          </div>
        </div>
        <div class="detail-section">
          <h4 class="section-title">案件信息</h4>
          <div class="info-grid">
            <div class="info-item">
              <span class="label">委托金额</span>
              <span class="value amount">¥{{ formatAmount(currentDetail.amount) }}</span>
            </div>
            <div class="info-item">
              <span class="label">创建时间</span>
              <span class="value">{{ currentDetail.create_time }}</span>
            </div>
            <div class="info-item">
              <span class="label">办结时间</span>
              <span class="value">{{ currentDetail.update_time }}</span>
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
import { ref, onMounted, onUnmounted, nextTick, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Money,
  Wallet,
  TrendCharts,
  Refresh,
  UserFilled
} from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import request from '@/api/request'

const loading = ref(false)
const detailLoading = ref(false)
const timeRange = ref('all')
const chartRef = ref(null)
let chartInstance = null

const incomeData = ref({
  total_income: 0,
  month_income: 0,
  year_income: 0,
  monthly_xaxis: [],
  monthly_list: [],
  case_list: []
})

const detailDialogVisible = ref(false)
const currentDetail = ref(null)

const filteredCaseList = computed(() => {
  const list = incomeData.value.case_list || []
  const now = new Date()
  if (timeRange.value === 'all') return list
  if (timeRange.value === 'month') {
    const monthStart = new Date(now.getFullYear(), now.getMonth(), 1).getTime()
    return list.filter(item => new Date(item.complete_time).getTime() >= monthStart)
  }
  if (timeRange.value === 'quarter') {
    const quarter = Math.floor(now.getMonth() / 3)
    const quarterStart = new Date(now.getFullYear(), quarter * 3, 1).getTime()
    return list.filter(item => new Date(item.complete_time).getTime() >= quarterStart)
  }
  if (timeRange.value === 'year') {
    const yearStart = new Date(now.getFullYear(), 0, 1).getTime()
    return list.filter(item => new Date(item.complete_time).getTime() >= yearStart)
  }
  return list
})

const formatAmount = (val) => {
  if (val === null || val === undefined) return '0.00'
  return Number(val).toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })
}

const initChart = () => {
  if (!chartRef.value) return
  chartInstance = echarts.init(chartRef.value)
  updateChart()
}

const updateChart = () => {
  if (!chartInstance) return
  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: function(params) {
        const item = params[0]
        return `${item.name}<br/>收益：¥${formatAmount(item.value)}`
      }
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: '10%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      data: incomeData.value.monthly_xaxis,
      axisLine: { lineStyle: { color: '#e4e7ed' } },
      axisLabel: { color: '#909399', fontSize: 12 }
    },
    yAxis: {
      type: 'value',
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
      axisLabel: {
        color: '#909399',
        fontSize: 12,
        formatter: (val) => '¥' + (val >= 10000 ? (val / 10000) + 'w' : val)
      }
    },
    series: [{
      name: '月收益',
      type: 'bar',
      data: incomeData.value.monthly_list,
      barWidth: '50%',
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#165DFF' },
          { offset: 1, color: '#69b1ff' }
        ])
      }
    }]
  }
  chartInstance.setOption(option)
}

const fetchIncomeData = async () => {
  loading.value = true
  try {
    const data = await request.get('/stats/lawyer-income')
    incomeData.value = data || incomeData.value
    await nextTick()
    if (!chartInstance) {
      initChart()
    } else {
      updateChart()
    }
  } catch (e) {
    ElMessage.error('收益数据加载失败')
  } finally {
    loading.value = false
  }
}

const handleTimeRangeChange = () => {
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

const handleResize = () => {
  chartInstance && chartInstance.resize()
}

onMounted(() => {
  fetchIncomeData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance && chartInstance.dispose()
  chartInstance = null
})
</script>

<style scoped>
.income-container {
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

.stats-cards {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 24px;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  transition: all 0.3s;
}

.stat-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.stat-icon-wrap {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  background: #e6f0ff;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
  flex-shrink: 0;
}

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 6px;
}

.stat-value {
  font-size: 26px;
  font-weight: 600;
  color: #303133;
}

.chart-card {
  padding: 24px;
  margin-bottom: 20px;
}

.card-title {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 20px;
}

.card-title h3 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
}

.card-subtitle {
  font-size: 13px;
  color: #909399;
}

.chart-container {
  width: 100%;
  height: 320px;
}

.case-list-card {
  padding: 24px;
}

.case-title-text {
  color: #303133;
  cursor: pointer;
  transition: color 0.3s;
}

.case-title-text:hover {
  color: #165DFF;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.username {
  font-size: 14px;
  color: #303133;
}

.amount-text {
  color: #e6a23c;
  font-weight: 600;
  font-size: 15px;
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
  gap: 24px;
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

.party-name {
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
</style>
