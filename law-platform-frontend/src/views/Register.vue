<template>
  <div class="register-container">
    <!-- 返回游客首页 -->
    <div class="back-home" @click="goGuestHome">
        <el-icon component="ArrowLeft" />
        <span>返回首页</span>
      </div>

    <div class="register-box">
      <div class="register-header">
        <h2>法律咨询资讯平台</h2>
        <p>专业、便捷、高效的法律服务</p>
      </div>

      <!-- 注册表单 -->
      <el-form
        ref="registerFormRef"
        :model="registerForm"
        :rules="registerRules"
        class="form-container"
        @submit.prevent="handleRegister"
      >
        <el-form-item prop="username">
          <el-input
            v-model="registerForm.username"
            placeholder="请输入用户名（3-20位）"
            size="large"
            prefix-icon="User"
          />
        </el-form-item>

        <el-form-item prop="password">
          <el-input
            v-model="registerForm.password"
            type="password"
            placeholder="请输入密码（6-20位）"
            size="large"
            prefix-icon="Lock"
            show-password
          />
        </el-form-item>

        <el-form-item prop="confirmPassword">
          <el-input
            v-model="registerForm.confirmPassword"
            type="password"
            placeholder="请确认密码"
            size="large"
            prefix-icon="Lock"
            show-password
          />
        </el-form-item>

        <el-form-item prop="phone">
          <el-input
            v-model="registerForm.phone"
            placeholder="请输入手机号"
            size="large"
            prefix-icon="Phone"
          />
        </el-form-item>

        <el-form-item prop="email">
          <el-input
            v-model="registerForm.email"
            placeholder="请输入邮箱"
            size="large"
            prefix-icon="Mail"
          />
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="registerLoading"
            class="submit-btn"
            native-type="submit"
          >
            完成注册
          </el-button>
        </el-form-item>
      </el-form>
      <div class="switch-tab-link">
        已有账号？<span @click="goLogin">去登录</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/store/user'
import request from '@/api/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const userStore = useUserStore()

// 加载状态
const registerLoading = ref(false)

// 表单引用
const registerFormRef = ref(null)

// 注册表单
const registerForm = reactive({
  username: '',
  password: '',
  confirmPassword: '',
  phone: '',
  email: ''
})

// 注册校验规则
const registerRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度为3-20位', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度为6-20位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== registerForm.password) {
          callback(new Error('两次输入的密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' }
  ]
}

// 返回游客首页
const goGuestHome = () => {
  router.push('/guest-home')
}

// 跳转到登录页
const goLogin = () => {
  router.push('/login')
}

// 注册
const handleRegister = async () => {
  if (!registerFormRef.value) return

  await registerFormRef.value.validate(async (valid) => {
    if (!valid) return

    registerLoading.value = true
    try {
      const data = await request.post('/auth/register', {
        username: registerForm.username,
        password: registerForm.password,
        phone: registerForm.phone,
        email: registerForm.email
      })

      ElMessage.success('注册成功，请登录')
      router.push('/login')
    } catch (error) {
      console.error('注册失败:', error)
    } finally {
      registerLoading.value = false
    }
  })
}
</script>

<style scoped>
.register-container {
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

.register-box {
  width: 520px;
  background: #ffffff;
  border-radius: 8px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.register-header {
  text-align: center;
  padding: 32px 40px 16px;
  background: #ffffff;
  border-bottom: 1px solid #f0f0f0;
}

.register-header h2 {
  font-size: 24px;
  color: #165DFF;
  margin-bottom: 8px;
  font-weight: 600;
}

.register-header p {
  font-size: 14px;
  color: #909399;
}

.form-container {
  padding: 20px 40px 40px;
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
