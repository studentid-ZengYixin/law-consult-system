<template>
  <div class="guest-layout">
    <!-- 顶部导航栏 -->
    <header class="guest-header">
      <div class="header-content">
        <div class="header-left">
          <h1 class="logo" @click="goGuestHome">法律咨询资讯平台</h1>
        </div>
        <nav class="header-nav">
          <router-link to="/guest-home" class="nav-item">首页</router-link>
          <router-link to="/lawyer/list" class="nav-item">律师推荐</router-link>
          <router-link to="/case-search" class="nav-item">判例检索</router-link>
          <router-link to="/knowledge" class="nav-item">法律知识智能检索</router-link>
          <router-link to="/ai-chat" class="nav-item">AI法律问答</router-link>
        </nav>
        <div class="header-right">
          <el-button type="primary" @click="goLogin">登录</el-button>
          <el-button class="btn-register" @click="goRegister">注册</el-button>
        </div>
      </div>
    </header>

    <!-- 主体内容区 -->
    <main class="guest-main">
      <div class="main-content">
        <slot />
      </div>
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()

const goGuestHome = () => {
  router.push('/guest-home')
}

const goLogin = () => {
  router.push('/login')
}

const goRegister = () => {
  router.push('/register')
}
</script>

<style scoped>
.guest-layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.guest-header {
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
  width: 220px;
}

.logo {
  font-size: 18px;
  font-weight: 600;
  color: #165DFF;
  margin: 0;
  cursor: pointer;
}

.logo:hover {
  color: #0d47a1;
}

.header-nav {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 32px;
  padding-left: 40px;
}

.nav-item {
  color: #606266;
  text-decoration: none;
  font-size: 14px;
  transition: all 0.3s;
}

.nav-item:hover {
  color: #165DFF;
}

.nav-item.router-link-active {
  color: #165DFF;
  font-weight: 600;
}

.header-right {
  width: 200px;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.header-right .el-button {
  padding: 8px 20px;
  font-size: 14px;
  border-radius: 8px;
  transition: all 0.3s;
}

.header-right .el-button:hover {
  box-shadow: 0 4px 12px rgba(22, 93, 255, 0.25);
}

.header-right .btn-register {
  border-color: #165DFF;
  color: #165DFF;
  background: #ffffff;
}

.header-right .btn-register:hover {
  background: #ecf2ff;
  border-color: #165DFF;
  color: #165DFF;
}

.guest-main {
  flex: 1;
  padding: 20px;
}

.main-content {
  max-width: 1400px;
  margin: 0 auto;
}
</style>