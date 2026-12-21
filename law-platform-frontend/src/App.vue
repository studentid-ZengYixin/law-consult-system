<template>
  <!-- 加载中显示空白，避免闪烁 -->
  <div v-if="isInitializing" style="min-height: 100vh;"></div>

  <!-- 独立布局页面（登录页、403等） -->
  <router-view v-else-if="$route.meta.layout === 'none'" />

  <!-- 已登录：后台 Layout 布局 -->
  <Layout v-else-if="userStore.isLoggedIn">
    <router-view />
  </Layout>

  <!-- 未登录：游客 GuestLayout 布局 -->
  <GuestLayout v-else>
    <router-view />
  </GuestLayout>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/store/user'
import Layout from '@/components/Layout.vue'
import GuestLayout from '@/components/GuestLayout.vue'

const userStore = useUserStore()
const route = useRoute()

// 标记初始化状态，等待 userStore 初始化完成
const isInitializing = ref(true)

// 监听 userInfo 变化，当初始化完成后取消加载状态
watch(() => userStore.userInfo, (newVal, oldVal) => {
  // 只有当首次完成初始化时才设置为 false
  // newVal 有值（初始化完成）或 oldVal 有值（之前就有）都说明初始化完成
  if (newVal !== null || oldVal !== undefined) {
    isInitializing.value = false
  }
}, { immediate: true })

// 如果已经有 userInfo，直接完成初始化
if (userStore.userInfo !== null) {
  isInitializing.value = false
} else {
  // 等待一段时间后强制取消加载状态（兜底）
  setTimeout(() => {
    isInitializing.value = false
  }, 1000)
}
</script>

<style>
#app {
  width: 100%;
  height: 100%;
}
</style>
