<template>
    <div class="dashboard-container">
      <div class="page-header">
        <h2>数据统计</h2>
      </div>

      <!-- 概览卡片 -->
      <div class="overview-cards">
        <el-row :gutter="20">
          <el-col :span="8">
            <div class="overview-card card">
              <div class="overview-icon" style="background: #e6f0ff;">
                <el-icon :size="32" color="#165DFF"><ChatDotRound /></el-icon>
              </div>
              <div class="overview-info">
                <span class="value">{{ overview.total_consult_session || 0 }}</span>
                <span class="label">咨询会话总数</span>
              </div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="overview-card card">
              <div class="overview-icon" style="background: #f0f9e6;">
                <el-icon :size="32" color="#67c23a"><CircleCheck /></el-icon>
              </div>
              <div class="overview-info">
                <span class="value">{{ overview.today_new_consult || 0 }}</span>
                <span class="label">今日新增咨询</span>
              </div>
            </div>
          </el-col>
          <el-col :span="8">
            <div class="overview-card card">
              <div class="overview-icon" style="background: #fff7e6;">
                <el-icon :size="32" color="#e6a23c;"><Message /></el-icon>
              </div>
              <div class="overview-info">
                <span class="value">{{ overview.total_message || 0 }}</span>
                <span class="label">消息总数</span>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- 图表区域 -->
      <el-row :gutter="20">
        <el-col :span="12">
          <div class="chart-card card">
            <h3>咨询趋势（近30天）</h3>
            <div ref="consultTrendChart" class="chart"></div>
          </div>
        </el-col>
        <el-col :span="12">
          <div class="chart-card card">
            <h3>案件类型分布</h3>
            <div ref="caseTypeChart" class="chart"></div>
          </div>
        </el-col>
      </el-row>

      <el-row :gutter="20" style="margin-top: 20px;">
        <el-col :span="12">
          <div class="chart-card card">
            <h3>律师执业领域分布</h3>
            <div ref="lawyerFieldChart" class="chart"></div>
          </div>
        </el-col>
        <el-col :span="12">
          <div class="chart-card card">
            <h3>委托状态分布</h3>
            <div ref="entrustStatusChart" class="chart"></div>
          </div>
        </el-col>
      </el-row>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import * as echarts from 'echarts'
import request from '@/api/request'

const overview = ref({})
const consultTrendChart = ref(null)
const caseTypeChart = ref(null)
const lawyerFieldChart = ref(null)
const entrustStatusChart = ref(null)

const initConsultTrendChart = async () => {
  try {
    const data = await request.get('/stats/consult-trend')
    const chart = echarts.init(consultTrendChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: {
        type: 'category',
        data: data.xAxis,
        axisLabel: { rotate: 45, fontSize: 10 }
      },
      yAxis: { type: 'value', name: '咨询量' },
      series: [{
        data: data.series,
        type: 'line',
        smooth: true,
        areaStyle: { color: '#e6f0ff' },
        lineStyle: { color: '#165DFF' },
        itemStyle: { color: '#165DFF' }
      }]
    })
  } catch (e) {
    console.error('获取咨询趋势失败', e)
  }
}

const initCaseTypeChart = async () => {
  try {
    const data = await request.get('/stats/case-type')
    const chart = echarts.init(caseTypeChart.value)
    chart.setOption({
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        data: data.map(item => ({ name: item.name, value: item.value })),
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' }
        }
      }]
    })
  } catch (e) {
    console.error('获取案件类型分布失败', e)
  }
}

const initLawyerFieldChart = async () => {
  try {
    const data = await request.get('/stats/lawyer-field')
    const chart = echarts.init(lawyerFieldChart.value)
    chart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: data.xAxis, axisLabel: { rotate: 45 } },
      yAxis: { type: 'value', name: '人数' },
      series: [{
        type: 'bar',
        data: data.series,
        itemStyle: { color: '#165DFF' }
      }]
    })
  } catch (e) {
    console.error('获取律师领域分布失败', e)
  }
}

const initEntrustStatusChart = async () => {
  try {
    const data = await request.get('/stats/entrust-status')
    const chart = echarts.init(entrustStatusChart.value)
    chart.setOption({
      tooltip: { trigger: 'item' },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        data: data.map(item => ({ name: item.name, value: item.value })),
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0, 0, 0, 0.5)' }
        }
      }]
    })
  } catch (e) {
    console.error('获取委托状态分布失败', e)
  }
}

const fetchOverview = async () => {
  try {
    overview.value = await request.get('/stats/overview')
  } catch (e) {
    console.error('获取概览失败', e)
  }
}

onMounted(() => {
  fetchOverview()
  initConsultTrendChart()
  initCaseTypeChart()
  initLawyerFieldChart()
  initEntrustStatusChart()
})
</script>

<style scoped>
.dashboard-container {
  padding: 0;
}

.page-header {
  margin-bottom: 24px;
}

.page-header h2 {
  font-size: 24px;
  font-weight: 600;
  color: #303133;
}

.overview-cards {
  margin-bottom: 20px;
}

.overview-card {
  display: flex;
  align-items: center;
  padding: 24px;
}

.overview-icon {
  width: 64px;
  height: 64px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 20px;
}

.overview-info {
  display: flex;
  flex-direction: column;
}

.overview-info .value {
  font-size: 32px;
  font-weight: 600;
  color: #303133;
}

.overview-info .label {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.chart-card {
  padding: 20px;
}

.chart-card h3 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
}

.chart {
  height: 300px;
}
</style>
