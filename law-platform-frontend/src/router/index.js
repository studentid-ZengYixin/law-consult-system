import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/store/user'
import { ElMessage } from 'element-plus'
import request from '@/api/request'

// 节流控制：无权限弹窗 3 秒内同一路径不重复弹出
let lastForbiddenTime = 0
let lastForbiddenPath = ''

// ============================================
// 路由表（全部平铺，布局由 App.vue 根据登录状态动态决定）
// ============================================
const routes = [
  // ===== 根路径重定向 =====
  {
    path: '/',
    redirect: '/guest-home'
  },

  // ===== 登录页（独立页面，无布局） =====
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true, layout: 'none', title: '登录' }
  },

  // ===== 注册页（独立页面，无布局） =====
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { public: true, layout: 'none', title: '注册' }
  },

  // ============================================
  // 公开路由（游客可访问，登录后也可访问）
  // meta.public: true 表示游客无需登录即可访问
  // ============================================
  {
    path: '/guest-home',
    name: 'GuestHome',
    component: () => import('@/views/GuestHome.vue'),
    meta: { public: true, title: '首页' }
  },
  {
    path: '/lawyer/list',
    name: 'LawyerList',
    component: () => import('@/views/LawyerList.vue'),
    meta: { public: true, title: '律师推荐' }
  },
  {
    path: '/lawyer/detail/:id',
    name: 'LawyerDetail',
    component: () => import('@/views/LawyerDetail.vue'),
    meta: { public: true, title: '律师详情' }
  },
  {
    path: '/case-search',
    name: 'CaseSearch',
    component: () => import('@/views/CaseSearch.vue'),
    meta: { public: true, title: '判例检索' }
  },
  {
    path: '/case-similar',
    name: 'CaseSimilar',
    component: () => import('@/views/CaseSimilar.vue'),
    meta: { public: true, title: '案情相似判例匹配' }
  },
  {
    path: '/knowledge',
    name: 'LegalKnowledge',
    component: () => import('@/views/LegalKnowledge.vue'),
    meta: { public: true, title: '法律知识智能检索' }
  },

  {
    path: '/ai-chat',
    name: 'AiChat',
    component: () => import('@/views/AiChat.vue'),
    meta: { title: 'AI法律问答', roles: ['user', 'lawyer', 'admin'] }
  },

  // ============================================
  // 私有路由（必须登录）
  // meta.roles: 允许访问的角色列表
  // ============================================
  {
    path: '/home',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { title: '首页', roles: ['user', 'lawyer', 'admin'] }
  },
  {
    path: '/consult',
    name: 'Consult',
    component: () => import('@/views/Consult.vue'),
    meta: { title: '我的咨询', roles: ['user', 'lawyer', 'admin'] }
  },
  {
    path: '/consult/:sessionId',
    name: 'ConsultDetail',
    component: () => import('@/views/Consult.vue'),
    meta: { title: '咨询会话', roles: ['user', 'lawyer', 'admin'] }
  },
  {
    path: '/contract',
    name: 'Contract',
    component: () => import('@/views/Contract.vue'),
    meta: { title: '案件委托与合同管理', roles: ['user', 'lawyer', 'admin'] }
  },
  {
    path: '/entrust-progress',
    name: 'EntrustProgress',
    component: () => import('@/views/EntrustProgress.vue'),
    meta: { title: '委托进展提醒', roles: ['user'] }
  },
  {
    path: '/user/center',
    name: 'UserCenter',
    component: () => import('@/views/UserCenter.vue'),
    meta: { title: '个人中心', roles: ['user', 'lawyer', 'admin'] }
  },
  {
    path: '/stats',
    name: 'Stats',
    component: () => import('@/views/Stats.vue'),
    meta: { title: '数据统计', roles: ['admin'] }
  },
  {
    path: '/admin-consult',
    name: 'AdminConsult',
    component: () => import('@/views/AdminConsult.vue'),
    meta: { title: '咨询会话管理', roles: ['admin'] }
  },
  {
    path: '/manage-running-case',
    name: 'RunningCaseManage',
    component: () => import('@/views/RunningCaseManage.vue'),
    meta: { title: '在办案件管理', roles: ['lawyer'] }
  },
  {
    path: '/income-statistics',
    name: 'IncomeStatistics',
    component: () => import('@/views/IncomeStatistics.vue'),
    meta: { title: '收益统计', roles: ['lawyer'] }
  },

  // ===== 403 错误页（独立页面，无布局） =====
  {
    path: '/403',
    name: 'Forbidden',
    component: {
      template: `
        <div style="display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:100vh;background:#f5f7fa;">
          <h1 style="font-size:120px;color:#165DFF;margin:0;">403</h1>
          <p style="font-size:18px;color:#606266;margin:16px 0 32px;">无权限访问该页面</p>
          <el-button type="primary" @click="goBack">返回首页</el-button>
        </div>
      `,
      methods: {
        goBack() {
          this.$router.push('/guest-home')
        }
      }
    },
    meta: { public: true, layout: 'none' }
  },

  // ===== 404 兜底 =====
  {
    path: '/:pathMatch(.*)*',
    redirect: '/guest-home'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// ============================================
// 全局路由守卫
// ============================================
router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  const token = userStore.token

  // 1. 独立布局页面（登录页、403等）直接放行
  if (to.meta.layout === 'none') {
    next()
    return
  }

  // 2. 公开路由（游客可访问）
  if (to.meta.public === true) {
    // 已登录状态下，拉取用户信息（如果没有的话）
    if (token && (!userStore.userInfo || !userStore.userInfo.role)) {
      try {
        const data = await request.get('/auth/info')
        userStore.setUserInfo(data)
      } catch (e) {
        // 拉取失败就当游客处理
        userStore.clearToken()
      }
    }
    next()
    return
  }

  // 3. 私有路由：无 token → 跳转登录
  if (!token) {
    const redirect = to.fullPath
    next({
      path: '/login',
      query: redirect ? { redirect } : {}
    })
    return
  }

  // 4. 有 token 但无用户角色信息 → 拉取用户信息
  if (!userStore.userInfo || !userStore.userInfo.role) {
    try {
      const data = await request.get('/auth/info')
      userStore.setUserInfo(data)
    } catch (e) {
      userStore.clearToken()
      next({
        path: '/login',
        query: { redirect: to.fullPath }
      })
      return
    }
  }

  // 5. 校验角色权限
  const allowedRoles = to.meta.roles
  if (allowedRoles && allowedRoles.length > 0) {
    const userRole = userStore.userInfo?.role
    if (!allowedRoles.includes(userRole)) {
      const now = Date.now()
      if (to.path !== lastForbiddenPath || now - lastForbiddenTime > 3000) {
        lastForbiddenTime = now
        lastForbiddenPath = to.path
        ElMessage.error('无权限访问该页面')
      }
      next('/403')
      return
    }
  }

  // 6. 全部校验通过，放行
  next()
})

export default router
