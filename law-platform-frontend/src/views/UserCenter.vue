<template>
    <div class="user-center-container">
      <div class="center-content">
        <!-- 左侧菜单 -->
        <div class="menu-panel card">
          <div class="menu-title">个人中心</div>
          <div class="menu-list">
            <div
              v-for="item in menuList"
              :key="item.key"
              class="menu-item"
              :class="{ active: activeMenu === item.key }"
              @click="handleMenuClick(item)"
            >
              <span class="menu-icon">{{ item.icon }}</span>
              <span class="menu-text">{{ item.label }}</span>
            </div>
          </div>
          <div class="menu-footer">
            <el-button type="danger" text @click="handleLogout">退出登录</el-button>
          </div>
        </div>

        <!-- 右侧内容区 -->
        <div class="content-panel card">
          <!-- 个人资料面板 -->
          <div v-if="activeMenu === 'profile'" class="panel-content">
            <h2 class="panel-title">基本资料</h2>

            <!-- 头像上传 -->
            <div class="avatar-section">
              <div class="avatar-wrapper" @click="triggerAvatarUpload">
                <el-avatar :size="80" :src="userInfo.avatar">
                  <el-icon :size="32"><UserFilled /></el-icon>
                </el-avatar>
                <div class="avatar-mask">
                  <span>更换头像</span>
                </div>
              </div>
              <div class="avatar-tip">
                <p>支持 JPG、PNG 格式</p>
                <p>文件大小不超过 2MB</p>
              </div>
              <input
                ref="avatarInputRef"
                type="file"
                accept="image/jpeg,image/png"
                style="display: none"
                @change="handleAvatarChange"
              />
            </div>

            <!-- 基础信息表单 -->
            <el-form ref="profileFormRef" :model="profileForm" :rules="profileRules" label-width="100px" class="profile-form">
              <el-form-item label="用户名" prop="username">
                <el-input v-model="profileForm.username" placeholder="请输入用户名（3-20位）" />
              </el-form-item>
              <el-form-item label="角色">
                <el-tag>{{ getRoleText(profileForm.role) }}</el-tag>
              </el-form-item>
              <el-form-item label="手机号" prop="phone">
                <el-input v-model="profileForm.phone" placeholder="请输入手机号" />
              </el-form-item>
              <el-form-item label="邮箱" prop="email">
                <el-input v-model="profileForm.email" placeholder="请输入邮箱" />
              </el-form-item>

              <el-form-item>
                <el-button type="primary" :loading="profileLoading" @click="handleSaveProfile">保存修改</el-button>
              </el-form-item>
            </el-form>

            <!-- 律师专属执业信息 -->
            <template v-if="userStore.isLawyer">
              <el-divider />
              <h3 class="section-title">执业信息</h3>
              <el-form ref="lawyerFormRef" :model="profileForm" :rules="lawyerRules" label-width="100px" class="profile-form">
                <el-form-item label="真实姓名" prop="real_name">
                  <el-input v-model="profileForm.real_name" placeholder="请输入真实姓名" />
                </el-form-item>
                <el-form-item label="执业证号">
                  <el-input v-model="profileForm.license_number" disabled />
                </el-form-item>
                <el-form-item label="执业领域" prop="practice_field">
                  <el-select v-model="profileForm.practice_field" placeholder="请选择执业领域" style="width: 100%">
                    <el-option v-for="field in practiceFields" :key="field" :label="field" :value="field" />
                  </el-select>
                </el-form-item>
                <el-form-item label="所属律所" prop="firm_name">
                  <el-input v-model="profileForm.firm_name" placeholder="请输入律所名称" />
                </el-form-item>
                <el-form-item label="个人简介" prop="introduction">
                  <el-input
                    v-model="profileForm.introduction"
                    type="textarea"
                    :rows="4"
                    :maxlength="500"
                    show-word-limit
                    placeholder="请输入个人简介"
                  />
                </el-form-item>

                <el-form-item>
                  <el-button type="primary" :loading="lawyerLoading" @click="handleSaveLawyer">保存执业信息</el-button>
                </el-form-item>
              </el-form>
            </template>
          </div>

          <!-- 账号安全面板 -->
          <div v-if="activeMenu === 'security'" class="panel-content">
            <h2 class="panel-title">修改登录密码</h2>

            <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-width="120px" class="password-form">
              <el-form-item label="原密码" prop="old_password">
                <el-input v-model="passwordForm.old_password" type="password" placeholder="请输入原密码" show-password />
              </el-form-item>
              <el-form-item label="新密码" prop="new_password">
                <el-input v-model="passwordForm.new_password" type="password" placeholder="请输入新密码" show-password />
                <div class="form-tip">密码长度6-20位，包含字母数字更安全</div>
              </el-form-item>
              <el-form-item label="确认新密码" prop="confirm_password">
                <el-input v-model="passwordForm.confirm_password" type="password" placeholder="请再次输入新密码" show-password />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :loading="passwordLoading" @click="handleChangePassword">确认修改</el-button>
              </el-form-item>
            </el-form>

            <div class="password-tip">修改密码后需要重新登录</div>
          </div>
        </div>
      </div>
    </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const router = useRouter()
const userStore = useUserStore()

// ========== 状态 ==========
const activeMenu = ref('profile')
const profileLoading = ref(false)
const lawyerLoading = ref(false)
const passwordLoading = ref(false)
const avatarInputRef = ref(null)
const lawyerFormRef = ref(null)

const avatarUploadLoading = ref(false)

// 执业领域选项
const practiceFields = ['合同纠纷', '劳动争议', '婚姻家庭', '刑事辩护', '交通事故']

// 菜单列表
const menuList = [
  { key: 'profile', label: '个人资料', icon: '👤' },
  { key: 'security', label: '账号安全', icon: '🔒' },
  { key: 'consult', label: '我的咨询', icon: '💬' },
  { key: 'contract', label: '我的委托', icon: '📋' }
]

// 用户信息
const userInfo = ref({
  avatar: '',
  username: '',
  role: '',
  phone: '',
  email: '',
  user_id: null,
  // 律师字段
  real_name: '',
  license_number: '',
  practice_field: '',
  firm_name: '',
  introduction: ''
})

// 个人资料表单
const profileForm = reactive({
  username: '',
  role: '',
  phone: '',
  email: '',
  // 律师字段
  real_name: '',
  license_number: '',
  practice_field: '',
  firm_name: '',
  introduction: ''
})

// 密码表单
const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

// 表单引用
const profileFormRef = ref(null)
const passwordFormRef = ref(null)

// ========== 方法 ==========

/**
 * 获取角色文字
 */
const getRoleText = (role) => {
  const map = { user: '普通用户', lawyer: '律师', admin: '管理员' }
  return map[role] || role
}

/**
 * 菜单点击
 */
const handleMenuClick = (item) => {
  if (item.key === 'consult') {
    router.push('/consult')
  } else if (item.key === 'contract') {
    router.push('/contract')
  } else {
    activeMenu.value = item.key
  }
}

/**
 * 获取用户信息
 */
const fetchUserInfo = async () => {
  try {
    const data = await request.get('/auth/info')
    Object.assign(userInfo.value, data)
    Object.assign(profileForm, data)
  } catch (e) {
    console.error('获取用户信息失败', e)
  }
}

/**
 * 触发头像上传
 */
const triggerAvatarUpload = () => {
  avatarInputRef.value?.click()
}

/**
 * 头像上传
 */
const handleAvatarChange = async (e) => {
  const file = e.target.files?.[0]
  if (!file) return

  // 前端校验
  const isImage = ['image/jpeg', 'image/png'].includes(file.type)
  const isLt2M = file.size / 1024 / 1024 < 2

  if (!isImage) {
    ElMessage.error('只能上传 JPG、PNG 格式的图片')
    return
  }
  if (!isLt2M) {
    ElMessage.error('图片大小不能超过 2MB')
    return
  }

  avatarUploadLoading.value = true
  try {
    const formData = new FormData()
    formData.append('avatar', file)

    const data = await request.put('/auth/profile', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })

    // 更新本地头像
    userInfo.value.avatar = data.avatar
    profileForm.avatar = data.avatar

    // 同步更新全局状态
    userStore.updateUserInfo({ avatar: data.avatar })

    ElMessage.success('头像上传成功')
  } catch (e) {
    console.error('头像上传失败', e)
  } finally {
    avatarUploadLoading.value = false
    // 清空input
    if (avatarInputRef.value) {
      avatarInputRef.value.value = ''
    }
  }
}

/**
 * 保存个人资料
 */
const handleSaveProfile = async () => {
  if (!profileFormRef.value) return

  await profileFormRef.value.validate(async (valid) => {
    if (!valid) return

    profileLoading.value = true
    try {
      // 只发送需要修改的字段
      const data = await request.put('/auth/profile', {
        username: profileForm.username,
        phone: profileForm.phone,
        email: profileForm.email
      })

      // 更新本地数据
      Object.assign(userInfo.value, profileForm)
      Object.assign(userInfo.value, data)

      // 同步更新全局状态
      userStore.updateUserInfo({
        username: profileForm.username,
        phone: profileForm.phone,
        email: profileForm.email,
        avatar: userInfo.value.avatar
      })

      ElMessage.success('信息修改成功')
    } catch (e) {
      console.error('保存失败:', e)
      ElMessage.error(e.message || '保存失败，请稍后重试')
    } finally {
      profileLoading.value = false
    }
  })
}

/**
 * 保存执业信息（仅律师）
 */
const handleSaveLawyer = async () => {
  if (!lawyerFormRef.value) return

  await lawyerFormRef.value.validate(async (valid) => {
    if (!valid) return

    lawyerLoading.value = true
    try {
      const data = await request.put('/auth/profile', {
        real_name: profileForm.real_name,
        practice_field: profileForm.practice_field,
        firm_name: profileForm.firm_name,
        introduction: profileForm.introduction
      })

      // 更新本地数据
      Object.assign(userInfo.value, data)

      ElMessage.success('执业信息保存成功')
    } catch (e) {
      console.error('保存失败', e)
    } finally {
      lawyerLoading.value = false
    }
  })
}

/**
 * 修改密码
 */
const handleChangePassword = async () => {
  if (!passwordFormRef.value) return

  await passwordFormRef.value.validate(async (valid) => {
    if (!valid) return

    if (passwordForm.new_password !== passwordForm.confirm_password) {
      ElMessage.error('两次输入的新密码不一致')
      return
    }

    passwordLoading.value = true
    try {
      await request.put('/auth/password', {
        old_password: passwordForm.old_password,
        new_password: passwordForm.new_password
      })

      ElMessage.success('密码修改成功，请重新登录')

      // 清除token并跳转登录
      userStore.clearToken()
      router.push('/login')
    } catch (e) {
      console.error('修改密码失败', e)
    } finally {
      passwordLoading.value = false
    }
  })
}

/**
 * 退出登录
 */
const handleLogout = async () => {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    userStore.clearToken()
    router.push('/login')
  } catch (e) {
    // 用户取消
  }
}

// ========== 表单校验规则 ==========
const profileRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 20, message: '用户名长度3-20位', trigger: 'blur' }
  ],
  phone: [
    { pattern: /^1[3-9]\d{9}$/, message: '请输入正确的手机号', trigger: 'blur' }
  ],
  email: [
    { pattern: /^[\w.-]+@[\w.-]+\.\w+$/, message: '请输入正确的邮箱', trigger: 'blur' }
  ]
}

// 律师执业信息校验规则
const lawyerRules = {
  real_name: [
    { required: true, message: '请输入真实姓名', trigger: 'blur' }
  ],
  practice_field: [
    { required: true, message: '请选择执业领域', trigger: 'change' }
  ]
}

const passwordRules = {
  old_password: [
    { required: true, message: '请输入原密码', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度6-20位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度6-20位', trigger: 'blur' }
  ]
}

// ========== 生命周期 ==========
onMounted(() => {
  fetchUserInfo()
})
</script>

<style scoped>
.user-center-container {
  padding: 0;
}

.center-content {
  display: flex;
  gap: 20px;
  min-height: calc(100vh - 140px);
}

/* 左侧菜单 */
.menu-panel {
  width: 220px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  padding: 0;
}

.menu-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  padding: 20px 20px 12px;
  border-bottom: 1px solid #f0f0f0;
}

.menu-list {
  flex: 1;
  padding: 12px 0;
}

.menu-item {
  display: flex;
  align-items: center;
  padding: 12px 20px;
  cursor: pointer;
  transition: all 0.2s;
  color: #606266;
  border-left: 3px solid transparent;
}

.menu-item:hover {
  background: #f5f7fa;
}

.menu-item.active {
  background: #ecf2ff;
  color: #165DFF;
  font-weight: 600;
  border-left-color: #165DFF;
}

.menu-icon {
  margin-right: 10px;
  font-size: 16px;
}

.menu-text {
  font-size: 14px;
}

.menu-footer {
  padding: 16px 20px;
  border-top: 1px solid #f0f0f0;
}

/* 右侧内容区 */
.content-panel {
  flex: 1;
  padding: 32px;
}

.panel-content {
  max-width: 600px;
}

.panel-title {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin: 0 0 24px 0;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
  margin: 16px 0;
}

/* 头像上传 */
.avatar-section {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid #f0f0f0;
}

.avatar-wrapper {
  position: relative;
  cursor: pointer;
  border-radius: 50%;
}

.avatar-wrapper:hover .avatar-mask {
  opacity: 1;
}

.avatar-mask {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.3s;
}

.avatar-mask span {
  color: #ffffff;
  font-size: 12px;
}

.avatar-tip p {
  margin: 0;
  font-size: 12px;
  color: #909399;
  line-height: 1.8;
}

/* 表单 */
.profile-form {
  margin-top: 24px;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

/* 密码表单 */
.password-form {
  margin-top: 24px;
}

.password-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 16px;
}
</style>
