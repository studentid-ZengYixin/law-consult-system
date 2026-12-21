<template>
    <div class="profile-container">
      <div class="page-header">
        <h2>个人中心</h2>
      </div>

      <div class="profile-content card">
        <el-tabs v-model="activeTab">
          <el-tab-pane label="基本信息" name="info">
            <el-form
              ref="formRef"
              :model="form"
              label-width="100px"
              class="profile-form"
            >
              <el-form-item label="用户名">
                <el-input v-model="form.username" disabled />
              </el-form-item>
              <el-form-item label="手机号">
                <el-input v-model="form.phone" placeholder="请输入手机号" />
              </el-form-item>
              <el-form-item label="邮箱">
                <el-input v-model="form.email" placeholder="请输入邮箱" />
              </el-form-item>
              <el-form-item label="头像">
                <el-input v-model="form.avatar" placeholder="头像URL" />
              </el-form-item>
              <el-form-item v-if="userStore.isLawyer">
                <template #label>
                  <span>真实姓名</span>
                </template>
                <el-input v-model="form.real_name" placeholder="请输入真实姓名" />
              </el-form-item>
              <el-form-item v-if="userStore.isLawyer" label="执业领域">
                <el-input v-model="form.practice_field" placeholder="请输入执业领域" />
              </el-form-item>
              <el-form-item v-if="userStore.isLawyer" label="律所名称">
                <el-input v-model="form.firm_name" placeholder="请输入律所名称" />
              </el-form-item>
              <el-form-item v-if="userStore.isLawyer" label="个人简介">
                <el-input
                  v-model="form.introduction"
                  type="textarea"
                  :rows="4"
                  placeholder="请输入个人简介"
                />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="handleUpdateProfile">保存修改</el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>

          <el-tab-pane label="修改密码" name="password">
            <el-form
              ref="pwdFormRef"
              :model="pwdForm"
              :rules="pwdRules"
              label-width="100px"
              class="profile-form"
            >
              <el-form-item label="原密码" prop="old_password">
                <el-input v-model="pwdForm.old_password" type="password" show-password />
              </el-form-item>
              <el-form-item label="新密码" prop="new_password">
                <el-input v-model="pwdForm.new_password" type="password" show-password />
              </el-form-item>
              <el-form-item label="确认密码" prop="confirm_password">
                <el-input v-model="pwdForm.confirm_password" type="password" show-password />
              </el-form-item>
              <el-form-item>
                <el-button type="primary" @click="handleChangePassword">修改密码</el-button>
              </el-form-item>
            </el-form>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import request from '@/api/request'

const userStore = useUserStore()

const activeTab = ref('info')
const formRef = ref(null)
const pwdFormRef = ref(null)

const form = reactive({
  username: '',
  phone: '',
  email: '',
  avatar: '',
  real_name: '',
  practice_field: '',
  firm_name: '',
  introduction: ''
})

const pwdForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: ''
})

const validateConfirm = (rule, value, callback) => {
  if (value !== pwdForm.new_password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const pwdRules = {
  old_password: [
    { required: true, message: '请输入原密码', trigger: 'blur' }
  ],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度为6-20位', trigger: 'blur' }
  ],
  confirm_password: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}

const fetchUserInfo = async () => {
  try {
    const data = await request.get('/auth/info')
    Object.assign(form, {
      username: data.username,
      phone: data.phone || '',
      email: data.email || '',
      avatar: data.avatar || '',
      real_name: data.lawyer_info?.real_name || '',
      practice_field: data.lawyer_info?.practice_field || '',
      firm_name: data.lawyer_info?.firm_name || '',
      introduction: data.lawyer_info?.introduction || ''
    })
  } catch (e) {
    console.error('获取用户信息失败', e)
  }
}

const handleUpdateProfile = async () => {
  try {
    const updateData = {
      phone: form.phone,
      email: form.email,
      avatar: form.avatar
    }
    if (userStore.isLawyer) {
      updateData.real_name = form.real_name
      updateData.practice_field = form.practice_field
      updateData.firm_name = form.firm_name
      updateData.introduction = form.introduction
    }
    await request.put('/auth/profile', updateData)
    ElMessage.success('修改成功')
    fetchUserInfo()
  } catch (e) {
    console.error('修改失败', e)
  }
}

const handleChangePassword = async () => {
  if (!pwdFormRef.value) return

  await pwdFormRef.value.validate(async (valid) => {
    if (!valid) return

    try {
      await request.put('/auth/password', {
        old_password: pwdForm.old_password,
        new_password: pwdForm.new_password
      })
      ElMessage.success('密码修改成功')
      pwdForm.old_password = ''
      pwdForm.new_password = ''
      pwdForm.confirm_password = ''
    } catch (e) {
      console.error('修改密码失败', e)
    }
  })
}

onMounted(() => {
  fetchUserInfo()
})
</script>

<style scoped>
.profile-container {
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

.profile-content {
  padding: 24px;
}

.profile-form {
  max-width: 600px;
  margin-top: 20px;
}
</style>
