<template>
    <div class="stats-container">
      <!-- 无权限提示 -->
      <div v-if="!userStore.isAdmin" class="no-permission card">
        <el-result
          icon="warning"
          title="无权限访问"
          sub-title="数据统计模块仅管理员可访问"
        >
          <template #extra>
            <el-button type="primary" @click="goHome">返回首页</el-button>
          </template>
        </el-result>
      </div>

      <template v-else>
        <!-- 页面标题区 -->
        <div class="page-header card">
          <div class="header-left">
            <div class="header-title">
              <span class="title-accent"></span>
              <h2 class="title-text">数据统计分析</h2>
            </div>
            <p class="header-subtitle">平台运营数据总览</p>
          </div>
          <el-button type="primary" :icon="Refresh" :loading="refreshing" @click="handleRefresh">
            刷新数据
          </el-button>
        </div>

        <!-- 核心指标卡片 -->
        <el-row :gutter="20" class="overview-row">
          <el-col :span="6">
            <div class="overview-card card">
              <div class="card-content">
                <div class="card-info">
                  <span class="card-label">咨询会话总数</span>
                  <span class="card-value">{{ overview.total_consult_session || 0 }}</span>
                  <span class="card-compare">较昨日 +{{ overview.today_new_consult || 0 }}</span>
                </div>
                <div class="card-icon" style="background: #e6f0ff;">
                  <el-icon :size="28" color="#165DFF"><ChatDotRound /></el-icon>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="overview-card card">
              <div class="card-content">
                <div class="card-info">
                  <span class="card-label">今日新增咨询</span>
                  <span class="card-value">{{ overview.today_new_consult || 0 }}</span>
                  <span class="card-compare">会话量</span>
                </div>
                <div class="card-icon" style="background: #f0f9e6;">
                  <el-icon :size="28" color="#67c23a"><CircleCheck /></el-icon>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="overview-card card">
              <div class="card-content">
                <div class="card-info">
                  <span class="card-label">案件委托总数</span>
                  <span class="card-value">{{ entrustTotal }}</span>
                  <span class="card-compare">全部状态</span>
                </div>
                <div class="card-icon" style="background: #fff7e6;">
                  <el-icon :size="28" color="#e6a23c;"><FolderOpened /></el-icon>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="overview-card card">
              <div class="card-content">
                <div class="card-info">
                  <span class="card-label">注册律师总数</span>
                  <span class="card-value">{{ lawyerTotal }}</span>
                  <span class="card-compare">执业律师</span>
                </div>
                <div class="card-icon" style="background: #fdf0ff;">
                  <el-icon :size="28" color="#9254de;"><User /></el-icon>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>

        <!-- 图表网格 -->
        <el-row :gutter="20" class="charts-row">
          <!-- 咨询趋势 -->
          <el-col :span="12">
            <div class="chart-card card">
              <h3 class="chart-title">咨询量趋势（近30天）</h3>
              <div ref="consultTrendChartRef" class="chart-container"></div>
            </div>
          </el-col>

          <!-- 案件类型分布 -->
          <el-col :span="12">
            <div class="chart-card card">
              <h3 class="chart-title">案件类型分布</h3>
              <div ref="caseTypeChartRef" class="chart-container"></div>
            </div>
          </el-col>
        </el-row>

        <el-row :gutter="20" class="charts-row">
          <!-- 律师领域分布 -->
          <el-col :span="12">
            <div class="chart-card card">
              <h3 class="chart-title">律师领域分布</h3>
              <div ref="lawyerFieldChartRef" class="chart-container"></div>
            </div>
          </el-col>

          <!-- 委托状态分布 -->
          <el-col :span="12">
            <div class="chart-card card">
              <h3 class="chart-title">委托状态分布</h3>
              <div ref="entrustStatusChartRef" class="chart-container"></div>
            </div>
          </el-col>
        </el-row>
      </template>
    </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const router = useRouter()
const userStore = useUserStore()

// ========== 状态 ==========
const refreshing = ref(false)

// 概览数据
const overview = ref({
  total_consult_session: 0,
  today_new_consult: 0,
  total_message: 0
})

// 图表数据
const consultTrendData = ref({ xAxis: [], series: [] })
const caseTypeData = ref([])
const lawyerFieldData = ref({ xAxis: [], series: [] })
const entrustStatusData = ref([])

// 计算属性
const entrustTotal = computed(() => {
  return entrustStatusData.value.reduce((sum, item) => sum + item.value, 0)
})

const lawyerTotal = computed(() => {
  return lawyerFieldData.value.series.reduce((sum, val) => sum + val, 0)
})

// 图表实例
const consultTrendChartRef = ref(null)
const caseTypeChartRef = ref(null)
const lawyerFieldChartRef = ref(null)
const entrustStatusChartRef = ref(null)

let consultTrendChart = null
let caseTypeChart = null
let lawyerFieldChart = null
let entrustStatusChart = null

// 窗口 resize 处理
let resizeHandler = null

// ========== 方法 ==========

/**
 * 返回首页
 */
const goHome = () => {
  router.push('/home')
}

/**
 * 刷新所有数据
 */
const handleRefresh = async () => {
  refreshing.value = true
  try {
    await fetchAllData()
    initAllCharts()
    ElMessage.success('数据已更新')
  } catch (e) {
    console.error('刷新数据失败', e)
  } finally {
    refreshing.value = false
  }
}

/**
 * 获取概览数据
 */
const fetchOverview = async () => {
  try {
    overview.value = await request.get('/stats/overview')
  } catch (e) {
    console.error('获取概览数据失败', e)
    overview.value = { total_consult_session: 0, today_new_consult: 0, total_message: 0 }
  }
}

/**
 * 获取咨询趋势
 */
const fetchConsultTrend = async () => {
  try {
    consultTrendData.value = await request.get('/stats/consult-trend')
  } catch (e) {
    console.error('获取咨询趋势失败', e)
    consultTrendData.value = { xAxis: [], series: [] }
  }
}

/**
 * 获取案件类型分布
 */
const fetchCaseType = async () => {
  try {
    caseTypeData.value = await request.get('/stats/case-type')
  } catch (e) {
    console.error('获取案件类型分布失败', e)
    caseTypeData.value = []
  }
}

/**
 * 获取律师领域分布
 */
const fetchLawyerField = async () => {
  try {
    lawyerFieldData.value = await request.get('/stats/lawyer-field')
  } catch (e) {
    console.error('获取律师领域分布失败', e)
    lawyerFieldData.value = { xAxis: [], series: [] }
  }
}

/**
 * 获取委托状态分布
 */
const fetchEntrustStatus = async () => {
  try {
    entrustStatusData.value = await request.get('/stats/entrust-status')
  } catch (e) {
    console.error('获取委托状态分布失败', e)
    entrustStatusData.value = []
  }
}

/**
 * 获取所有数据
 */
const fetchAllData = async () => {
  await Promise.all([
    fetchOverview(),
    fetchConsultTrend(),
    fetchCaseType(),
    fetchLawyerField(),
    fetchEntrustStatus()
  ])
}

/**
 * 初始化咨询趋势图
 */
const initConsultTrendChart = () => {
  if (!consultTrendChartRef.value) return

  if (!consultTrendChart) {
    consultTrendChart = echarts.init(consultTrendChartRef.value)
  }

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: '{b}<br/>咨询量: {c}'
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
      data: consultTrendData.value.xAxis || [],
      axisLabel: {
        rotate: 45,
        fontSize: 10,
        color: '#909399'
      },
      axisLine: { lineStyle: { color: '#e0e0e0' } }
    },
    yAxis: {
      type: 'value',
      min: 0,
      axisLabel: { color: '#909399' },
      splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }
    },
    series: [{
      data: consultTrendData.value.series || [],
      type: 'line',
      smooth: true,
      lineStyle: { color: '#165DFF', width: 2 },
      itemStyle: { color: '#165DFF' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(22, 93, 255, 0.3)' },
          { offset: 1, color: 'rgba(22, 93, 255, 0.05)' }
        ])
      },
      symbol: 'circle',
      symbolSize: 6
    }]
  }

  consultTrendChart.setOption(option)
}

/**
 * 初始化案件类型饼图
 */
const initCaseTypeChart = () => {
  if (!caseTypeChartRef.value) return

  if (!caseTypeChart) {
    caseTypeChart = echarts.init(caseTypeChartRef.value)
  }

  // 蓝色系渐变色
  const colors = ['#165DFF', '#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe', '#dbeafe']

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'vertical',
      right: '5%',
      top: 'center',
      textStyle: { color: '#606266' }
    },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['35%', '50%'],
      avoidLabelOverlap: true,
      itemStyle: {
        borderColor: '#fff',
        borderWidth: 2
      },
      label: { show: false },
      emphasis: {
        label: { show: false },
        itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.3)' }
      },
      data: (caseTypeData.value || []).map((item, index) => ({
        name: item.name,
        value: item.value,
        itemStyle: { color: colors[index % colors.length] }
      }))
    }]
  }

  caseTypeChart.setOption(option)
}

/**
 * 初始化律师领域柱状图
 */
const initLawyerFieldChart = () => {
  if (!lawyerFieldChartRef.value) return

  if (!lawyerFieldChart) {
    lawyerFieldChart = echarts.init(lawyerFieldChartRef.value)
  }

  const option = {
    tooltip: {
      trigger: 'axis',
      formatter: '{b}: {c} 人'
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
      data: lawyerFieldData.value.xAxis || [],
      axisLabel: {
        rotate: 30,
        fontSize: 11,
        color: '#909399'
      },
      axisLine: { lineStyle: { color: '#e0e0e0' } }
    },
    yAxis: {
      type: 'value',
      min: 0,
      axisLabel: { color: '#909399' },
      splitLine: { lineStyle: { color: '#f0f0f0', type: 'dashed' } }
    },
    series: [{
      data: lawyerFieldData.value.series || [],
      type: 'bar',
      barWidth: '50%',
      itemStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: '#165DFF' },
          { offset: 1, color: '#60a5fa' }
        ]),
        borderRadius: [4, 4, 0, 0]
      }
    }]
  }

  lawyerFieldChart.setOption(option)
}

/**
 * 初始化委托状态环形图
 */
const initEntrustStatusChart = () => {
  if (!entrustStatusChartRef.value) return

  if (!entrustStatusChart) {
    entrustStatusChart = echarts.init(entrustStatusChartRef.value)
  }

  const colors = ['#165DFF', '#3b82f6', '#60a5fa', '#93c5fd', '#bfdbfe']
  const total = entrustTotal.value

  const option = {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c} ({d}%)'
    },
    legend: {
      orient: 'horizontal',
      bottom: '5%',
      textStyle: { color: '#606266' }
    },
    graphic: [{
      type: 'text',
      left: 'center',
      top: '35%',
      style: {
        text: total.toString(),
        fill: '#303133',
        fontSize: 28,
        fontWeight: 'bold'
      }
    }, {
      type: 'text',
      left: 'center',
      top: '48%',
      style: {
        text: '委托总数',
        fill: '#909399',
        fontSize: 12
      }
    }],
    series: [{
      type: 'pie',
      radius: ['50%', '70%'],
      center: ['50%', '45%'],
      avoidLabelOverlap: true,
      itemStyle: {
        borderColor: '#fff',
        borderWidth: 2
      },
      label: { show: false },
      emphasis: {
        label: { show: false }
      },
      data: (entrustStatusData.value || []).map((item, index) => ({
        name: item.name,
        value: item.value,
        itemStyle: { color: colors[index % colors.length] }
      }))
    }]
  }

  entrustStatusChart.setOption(option)
}

/**
 * 初始化所有图表
 */
const initAllCharts = () => {
  initConsultTrendChart()
  initCaseTypeChart()
  initLawyerFieldChart()
  initEntrustStatusChart()
}

/**
 * 窗口自适应
 */
const handleResize = () => {
  consultTrendChart?.resize()
  caseTypeChart?.resize()
  lawyerFieldChart?.resize()
  entrustStatusChart?.resize()
}

/**
 * 销毁所有图表
 */
const disposeAllCharts = () => {
  consultTrendChart?.dispose()
  caseTypeChart?.dispose()
  lawyerFieldChart?.dispose()
  entrustStatusChart?.dispose()

  consultTrendChart = null
  caseTypeChart = null
  lawyerFieldChart = null
  entrustStatusChart = null
}

// ========== 生命周期 ==========
onMounted(async () => {
  // 非管理员不加载数据
  if (!userStore.isAdmin) return

  // 获取所有数据
  await fetchAllData()

  // 初始化图表
  initAllCharts()

  // 监听窗口变化
  resizeHandler = handleResize
  window.addEventListener('resize', resizeHandler)
})

onUnmounted(() => {
  // 移除窗口监听
  if (resizeHandler) {
    window.removeEventListener('resize', resizeHandler)
  }

  // 销毁图表
  disposeAllCharts()
})
</script>

<style scoped>
.stats-container {
  padding: 0;
}

/* 无权限 */
.no-permission {
  padding: 80px 20px;
  text-align: center;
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

/* 指标卡片 */
.overview-row {
  margin-bottom: 20px;
}

.overview-card {
  padding: 20px;
  transition: all 0.3s;
}

.overview-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(22, 93, 255, 0.1);
}

.card-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-info {
  display: flex;
  flex-direction: column;
}

.card-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.card-value {
  font-size: 28px;
  font-weight: 600;
  color: #165DFF;
  line-height: 1;
  margin-bottom: 8px;
}

.card-compare {
  font-size: 12px;
  color: #909399;
}

.card-icon {
  width: 56px;
  height: 56px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 图表网格 */
.charts-row {
  margin-bottom: 20px;
}

.chart-card {
  padding: 20px;
}

.chart-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 16px 0;
}

.chart-container {
  height: 350px;
  width: 100%;
}
</style>
