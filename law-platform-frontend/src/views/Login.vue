<template>
  <div class="login-container">
    <!-- 返回游客首页 -->
    <div class="back-home" @click="goGuestHome">
        <el-icon component="ArrowLeft" />
        <span>返回首页</span>
      </div>

    <div class="login-box">
      <div class="login-header">
        <h2>法律咨询资讯平台</h2>
        <p>专业、便捷、高效的法律服务</p>
      </div>

      <!-- 登录表单 -->
      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        class="form-container"
        @submit.prevent="handleLogin"
      >
        <!-- 身份选择 -->
        <el-form-item prop="role" class="role-select">
          <span class="role-label">选择身份</span>
          <el-radio-group v-model="loginForm.role">
            <el-radio label="user" class="role-option">
              <span class="role-icon">👤</span>
              <span>普通用户</span>
            </el-radio>
            <el-radio label="lawyer" class="role-option">
              <span class="role-icon">⚖️</span>
              <span>执业律师</span>
            </el-radio>
            <el-radio label="admin" class="role-option">
              <span class="role-icon">🔧</span>
              <span>平台管理员</span>
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="请输入用户名"
            size="large"
            prefix-icon="User"
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="请输入密码"
            size="large"
            prefix-icon="Lock"
            show-password
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loginLoading"
            class="submit-btn"
            native-type="submit"
          >
            登 录
          </el-button>
        </el-form-item>
      </el-form>
      <div class="switch-tab-link">
        没有账号？<span @click="goRegister">去注册</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/store/user'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

// 加载状态
const loginLoading = ref(false)

// 表单引用
const loginFormRef = ref(null)

// 登录表单
const loginForm = reactive({
  role: 'user',
  username: '',
  password: ''
})

// 登录校验规则
const loginRules = {
  role: [
    { required: true, message: '请选择登录身份', trigger: 'change' }
  ],
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度为6-20位', trigger: 'blur' }
  ]
}

// 返回游客首页
const goGuestHome = () => {
  router.push('/guest-home')
}

// 跳转到注册页
const goRegister = () => {
  router.push('/register')
}

// 登录
const handleLogin = async () => {
  if (!loginFormRef.value) return

  await loginFormRef.value.validate(async (valid) => {
    if (!valid) return

    loginLoading.value = true
    try {
      const data = await request.post('/auth/login', {
        username: loginForm.username,
        password: loginForm.password,
        role: loginForm.role
      })

      userStore.setToken(data.access_token)
      userStore.setUserInfo(data.user_info)

      ElMessage.success('登录成功')

      // 登录成功后跳转：优先跳回 redirect 地址，否则跳 /home
      const redirect = route.query.redirect
      if (redirect && typeof redirect === 'string' && redirect !== '/login') {
        router.push(redirect)
      } else {
        router.push('/home')
      }
    } catch (error) {
      console.error('登录失败:', error)
    } finally {
      loginLoading.value = false
    }
  })
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  position: relative;
  padding: 20px;
}

.back-home {
  position: absolute;
  top: 20px;
  left: 20px;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #165DFF;
  font-size: 14px;
  cursor: pointer;
  transition: opacity 0.3s;
}

.back-home:hover {
  opacity: 0.7;
}

.login-box {
  width: 520px;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.login-header {
  text-align: center;
  padding: 32px 40px 16px;
  background: #ffffff;
  border-bottom: 1px solid #f0f0f0;
}

.login-header h2 {
  font-size: 24px;
  color: #165DFF;
  margin-bottom: 8px;
  font-weight: 600;
}

.login-header p {
  font-size: 14px;
  color: #909399;
}

.form-container {
  padding: 20px 40px 40px;
}

/* 身份选择 */
.role-select {
  margin-bottom: 20px;
}

.role-label {
  display: block;
  font-size: 14px;
  color: #606266;
  margin-bottom: 12px;
}

.role-option {
  margin-right: 24px;
}

.role-icon {
  font-size: 20px;
  margin-right: 6px;
}

.form-container :deep(.el-radio__input.is-checked .el-radio__inner) {
  border-color: #165DFF;
  background-color: #165DFF;
}

.form-container :deep(.el-radio__input.is-checked + .el-radio__label) {
  color: #165DFF;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 16px;
  background: #165DFF;
  border: none;
}

.submit-btn:hover {
  background: #0e42d2;
}

.switch-tab-link {
  text-align: center;
  margin-top: 16px;
  font-size: 14px;
  color: #606266;
}

.switch-tab-link span {
  color: #165DFF;
  cursor: pointer;
}

.switch-tab-link span:hover {
  text-decoration: underline;
}
</style>
