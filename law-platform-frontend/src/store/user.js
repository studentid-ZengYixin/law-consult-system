import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import request from '@/api/request'

export const useUserStore = defineStore('user', () => {
  // 状态
  const token = ref('')
  const userInfo = ref(null)
  const isLoading = ref(false) // 标记是否正在加载用户信息

  // 计算属性
  const isLoggedIn = computed(() => !!token.value && !!userInfo.value)
  const userRole = computed(() => userInfo.value?.role || '')
  const isAdmin = computed(() => userRole.value === 'admin')
  const isLawyer = computed(() => userRole.value === 'lawyer')
  const isUser = computed(() => userRole.value === 'user')

  // 方法
  function setToken(newToken) {
    token.value = newToken
    if (newToken) {
      localStorage.setItem('token', newToken)
    } else {
      localStorage.removeItem('token')
    }
  }

  function setUserInfo(info) {
    userInfo.value = info
    if (info) {
      localStorage.setItem('userInfo', JSON.stringify(info))
    } else {
      localStorage.removeItem('userInfo')
    }
  }

  // 局部更新用户信息（用于修改资料后同步）
  function updateUserInfo(partialInfo) {
    if (userInfo.value) {
      userInfo.value = { ...userInfo.value, ...partialInfo }
      localStorage.setItem('userInfo', JSON.stringify(userInfo.value))
    }
  }

  function clearToken() {
    token.value = ''
    userInfo.value = null
    localStorage.removeItem('token')
    localStorage.removeItem('userInfo')
  }

  // 页面加载时初始化：从 localStorage 恢复数据
  async function initUserInfo() {
    const savedToken = localStorage.getItem('token')
    const savedInfo = localStorage.getItem('userInfo')

    if (savedToken) {
      token.value = savedToken
    }

    // 如果有 token，尝试从 localStorage 恢复 userInfo
    if (savedInfo) {
      try {
        userInfo.value = JSON.parse(savedInfo)
      } catch (e) {
        localStorage.removeItem('userInfo')
      }
    }

    // 如果有 token 但没有 userInfo，尝试从服务器获取
    if (savedToken && !userInfo.value) {
      await fetchUserInfo()
    }
  }

  // 从服务器获取用户信息
  async function fetchUserInfo() {
    if (isLoading.value) return // 防止重复请求
    if (!token.value) return

    isLoading.value = true
    try {
      const data = await request.get('/auth/info')
      setUserInfo(data)
    } catch (e) {
      // 获取失败，清除登录状态
      clearToken()
    } finally {
      isLoading.value = false
    }
  }

  // 页面加载时初始化
  initUserInfo()

  return {
    token,
    userInfo,
    isLoggedIn,
    userRole,
    isAdmin,
    isLawyer,
    isUser,
    setToken,
    setUserInfo,
    updateUserInfo,
    clearToken,
    initUserInfo,
    fetchUserInfo
  }
})
