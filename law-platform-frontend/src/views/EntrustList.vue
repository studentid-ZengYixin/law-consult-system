<template>
    <div class="entrust-container">
      <div class="page-header">
        <h2>委托管理</h2>
      </div>

      <!-- 筛选 -->
      <div class="filter-bar card">
        <el-select v-model="statusFilter" placeholder="委托状态" clearable @change="fetchEntrustList">
          <el-option label="待确认" value="pending" />
          <el-option label="已接受" value="accepted" />
          <el-option label="办理中" value="processing" />
          <el-option label="已完成" value="completed" />
          <el-option label="已取消" value="canceled" />
        </el-select>
      </div>

      <!-- 委托列表 -->
      <div class="entrust-list">
        <el-empty v-if="entrustList.length === 0" description="暂无委托记录" />

        <div v-else class="entrust-grid">
          <div v-for="item in entrustList" :key="item.id" class="entrust-card card">
            <div class="card-header">
              <h3>{{ item.title }}</h3>
              <el-tag :type="getStatusType(item.status)">
                {{ getStatusText(item.status) }}
              </el-tag>
            </div>

            <div class="entrust-parties">
              <div class="party">
                <span class="label">委托人：</span>
                <span>{{ item.user_info?.username }}</span>
              </div>
              <div class="party">
                <span class="label">受托律师：</span>
                <span>{{ item.lawyer_info?.real_name }}</span>
              </div>
            </div>

            <div class="entrust-info">
              <span v-if="item.amount">委托金额：¥{{ item.amount }}</span>
              <span>创建时间：{{ item.create_time }}</span>
            </div>

            <div class="card-actions" v-if="item.status === 'pending' && userStore.isUser">
              <el-button size="small" @click="handleCancel(item.id)">取消委托</el-button>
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
          layout="total, sizes, prev, pager, next"
          @size-change="fetchEntrustList"
          @current-change="fetchEntrustList"
        />
      </div>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const userStore = useUserStore()

const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const entrustList = ref([])
const statusFilter = ref('')

const statusMap = {
  pending: { text: '待确认', type: 'warning' },
  accepted: { text: '已接受', type: 'success' },
  processing: { text: '办理中', type: 'primary' },
  completed: { text: '已完成', type: 'info' },
  canceled: { text: '已取消', type: 'danger' }
}

const getStatusText = (status) => statusMap[status]?.text || status
const getStatusType = (status) => statusMap[status]?.type || 'info'

const fetchEntrustList = async () => {
  try {
    const data = await request.get('/contract/list', {
      params: {
        page: page.value,
        page_size: pageSize.value,
        status: statusFilter.value,
        role_view: userStore.isUser ? 'my_entrust' : 'my_accept'
      }
    })
    entrustList.value = data.list
    total.value = data.total
  } catch (e) {
    console.error('获取委托列表失败', e)
  }
}

const handleCancel = async (id) => {
  try {
    await ElMessageBox.confirm('确定要取消该委托吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await request.put(`/contract/cancel/${id}`)
    ElMessage.success('委托已取消')
    fetchEntrustList()
  } catch (e) {
    if (e !== 'cancel') {
      console.error('取消委托失败', e)
    }
  }
}

onMounted(() => {
  fetchEntrustList()
})
</script>

<style scoped>
.entrust-container {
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

.filter-bar {
  margin-bottom: 24px;
}

.entrust-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(360px, 1fr));
  gap: 20px;
}

.entrust-card {
  padding: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-right: 12px;
}

.entrust-parties {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.party {
  font-size: 14px;
}

.party .label {
  color: #909399;
}

.entrust-info {
  display: flex;
  gap: 20px;
  font-size: 14px;
  color: #606266;
  margin-bottom: 12px;
}

.card-actions {
  border-top: 1px solid #f0f0f0;
  padding-top: 12px;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}
</style>
