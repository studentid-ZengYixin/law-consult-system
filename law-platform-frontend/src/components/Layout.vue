<template>
  <div class="layout-container">
    <!-- 顶部导航栏 -->
    <header class="layout-header">
      <div class="header-content">
        <div class="header-left">
          <h1 class="logo">法律咨询系统</h1>
        </div>
        <nav class="header-nav">
          <router-link to="/home" class="nav-item">首页</router-link>
          <router-link to="/lawyer/list" class="nav-item">{{ userStore.isAdmin ? '律师管理' : '找律师' }}</router-link>
          <router-link to="/case-search" class="nav-item">{{ userStore.isAdmin ? '案例管理' : '案例检索' }}</router-link>
          <router-link to="/knowledge" class="nav-item">法律知识</router-link>
          <router-link to="/ai-chat" class="nav-item">AI法律问答</router-link>
          <router-link v-if="userStore.isAdmin" to="/contract" class="nav-item">案例委托与合同管理</router-link>
          <router-link v-if="userStore.isUser" to="/consult" class="nav-item">我的咨询</router-link>
          <router-link v-if="userStore.isLawyer" to="/consult" class="nav-item">咨询管理</router-link>
          <router-link v-if="userStore.isUser" to="/contract" class="nav-item">我的案件与合同</router-link>
          <router-link v-if="userStore.isLawyer" to="/contract" class="nav-item">案件委托与合同管理</router-link>
          <router-link v-if="userStore.isAdmin" to="/admin-consult" class="nav-item">咨询会话管理</router-link>
          <router-link v-if="userStore.isAdmin" to="/stats" class="nav-item">数据统计</router-link>
        </nav>
        <div class="header-right">
          <el-dropdown @command="handleCommand" trigger="click">
            <span class="user-info">
              <el-avatar :size="32" :icon="UserFilled" />
              <span class="username">{{ userStore.userInfo?.username || '用户' }}</span>
              <el-icon class="el-icon--right"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人中心</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </header>

    <!-- 主体内容区 -->
    <main class="layout-main">
      <div class="main-content">
        <slot />
      </div>
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import { UserFilled, ArrowDown } from '@element-plus/icons-vue'
import { ElMessageBox } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/user/center')
  } else if (command === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      userStore.clearToken()
      router.push('/guest-home')
    }).catch(() => {})
  }
}
</script>

<style scoped>
.layout-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.layout-header {
  height: 60px;
  background: #ffffff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  position: sticky;
  top: 0;
  z-index: 1000;
}

.header-content {
  max-width: 1400px;
  margin: 0 auto;
  height: 100%;
  display: flex;
  align-items: center;
  padding: 0 20px;
}

.header-left {
  width: 200px;
}

.logo {
  font-size: 18px;
  font-weight: 600;
  color: #165DFF;
  margin: 0;
}

.header-nav {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 40px;
}

.nav-item {
  padding: 8px 16px;
  color: #606266;
  text-decoration: none;
  border-radius: 4px;
  font-size: 14px;
  transition: all 0.3s;
}

.nav-item:hover {
  color: #165DFF;
  background: #f5f7fa;
}

.nav-item.router-link-active {
  color: #165DFF;
  background: #e6f0ff;
}

.header-right {
  width: 200px;
  display: flex;
  justify-content: flex-end;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
}

.user-info:hover {
  background: #f5f7fa;
}

.username {
  font-size: 14px;
  color: #303133;
}

.layout-main {
  flex: 1;
  min-height: calc(100vh - 60px);
  padding: 20px;
  background: #f5f7fa;
}

.main-content {
  max-width: 1400px;
  margin: 0 auto;
}
</style>
