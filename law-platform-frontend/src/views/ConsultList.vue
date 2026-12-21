<template>
    <div class="consult-list-container">
      <div class="page-header">
        <h2>我的咨询</h2>
      </div>

      <div class="consult-list">
        <el-empty v-if="sessionList.length === 0" description="暂无咨询记录">
          <router-link to="/lawyers">
            <el-button type="primary">去找律师</el-button>
          </router-link>
        </el-empty>

        <div v-else class="session-grid">
          <router-link
            v-for="session in sessionList"
            :key="session.session_id"
            :to="`/consult/${session.session_id}`"
            class="session-card card"
          >
            <div class="session-header">
              <el-avatar :size="48" :src="session.other_user.avatar">
                <el-icon><UserFilled /></el-icon>
              </el-avatar>
              <div class="session-info">
                <h4>{{ session.other_user.real_name }}</h4>
                <span class="practice-field">{{ session.other_user.practice_field }}</span>
              </div>
              <el-tag :type="session.status === 'ongoing' ? 'success' : 'info'">
                {{ session.status === 'ongoing' ? '进行中' : '已结束' }}
              </el-tag>
            </div>
            <div class="session-preview">
              <span class="last-message">{{ session.last_message || '暂无消息' }}</span>
              <span class="last-time">{{ session.last_msg_time }}</span>
            </div>
            <div class="session-footer">
              <span class="unread" v-if="session.unread_count > 0">
                <el-badge :value="session.unread_count" :max="99" /> 未读消息
              </span>
            </div>
          </router-link>
        </div>
      </div>

      <div v-if="total > 0" class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @size-change="fetchSessionList"
          @current-change="fetchSessionList"
        />
      </div>
    </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import request from '@/api/request'

const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const sessionList = ref([])

const fetchSessionList = async () => {
  try {
    const data = await request.get('/consult/session/list', {
      params: {
        page: page.value,
        page_size: pageSize.value
      }
    })
    sessionList.value = data.list
    total.value = data.total
  } catch (e) {
    console.error('获取会话列表失败', e)
  }
}

onMounted(() => {
  fetchSessionList()
})
</script>

<style scoped>
.consult-list-container {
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

.session-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
}

.session-card {
  display: flex;
  flex-direction: column;
  padding: 20px;
  text-decoration: none;
  transition: all 0.3s;
}

.session-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

.session-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.session-info {
  flex: 1;
}

.session-info h4 {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.practice-field {
  font-size: 12px;
  color: #909399;
}

.session-preview {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 12px;
}

.last-message {
  display: block;
  font-size: 14px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-bottom: 4px;
}

.last-time {
  font-size: 12px;
  color: #909399;
}

.session-footer {
  font-size: 14px;
  color: #909399;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 24px;
}
</style>
