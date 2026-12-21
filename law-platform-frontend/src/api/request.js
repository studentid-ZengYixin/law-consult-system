import axios from 'axios'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/store/user'
import router from '@/router'

// 后端静态资源基础访问地址。
// 使用相对路径：开发环境走 Vite 的 /uploads 代理，生产环境走同源反向代理，
// 不再写死 127.0.0.1:5000，避免换部署环境后地址失效。
export const BASE_UPLOAD_PREFIX = '/uploads'

/**
 * 拼接完整图片地址，空/无效路径直接返回空字符串，不产生请求
 * @param {String} filePath 后端返回相对文件路径
 * @returns 完整可访问URL / 空字符串
 */
export function getFullUploadImg(filePath) {
  // 过滤空、空白、null、undefined无效值
  if (!filePath || String(filePath).trim() === '') return ''
  // 过滤占位无意义标识（后端返回[图片]文本标记的场景）
  if (filePath === '[图片]') return ''
  // 过滤纯数字（可能是文件ID而非路径）
  if (/^\d+$/.test(filePath)) return ''
  // 处理路径斜杠重复问题
  let cleanPath = filePath.startsWith('/') ? filePath.slice(1) : filePath
  return `${BASE_UPLOAD_PREFIX}/${cleanPath}`
}

/**
 * 鉴权下载上传的文档（合同 / 法律文书等）。
 * 后端 /uploads 对非图片资源要求登录；直接用 <a href>/window.open 不会带
 * Authorization 头会被 401 拒绝，这里用带 token 的请求取回 blob 再触发下载。
 * @param {String} filePath 后端返回相对文件路径
 */
export async function downloadUpload(filePath) {
  if (!filePath) return
  const clean = String(filePath).replace(/^\/+/, '')
  try {
    const userStore = useUserStore()
    const resp = await axios.get(`${BASE_UPLOAD_PREFIX}/${clean}`, {
      responseType: 'blob',
      headers: userStore.token ? { Authorization: `Bearer ${userStore.token}` } : {}
    })
    const url = URL.createObjectURL(resp.data)
    const a = document.createElement('a')
    a.href = url
    a.download = clean.split('/').pop() || 'download'
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  } catch (e) {
    showError('download_failed', '文件下载失败，请检查登录状态')
  }
}

// 错误提示节流控制
const lastErrorTime = {}
const ERROR_THROTTLE_MS = 3000

const showError = (key, message) => {
  const now = Date.now()
  if (!lastErrorTime[key] || now - lastErrorTime[key] > ERROR_THROTTLE_MS) {
    lastErrorTime[key] = now
    ElMessage.error(message)
  }
}

// 创建Axios实例
const request = axios.create({
  baseURL: '/api',
  timeout: 10000
})

// 请求拦截器
request.interceptors.request.use(
  (config) => {
    // 从Pinia获取token
    const userStore = useUserStore()
    if (userStore.token) {
      config.headers.Authorization = `Bearer ${userStore.token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器
request.interceptors.response.use(
  (response) => {
    const res = response.data

    // 统一解构后端返回格式
    if (res.code === 200) {
      return res.data
    }

    // 登录过期
    if (res.code === 401) {
      const userStore = useUserStore()
      userStore.clearToken()
      router.push('/login')
      showError('auth_expired', '登录已过期，请重新登录')
      return Promise.reject(new Error(res.msg || '登录已过期'))
    }

    // 其他错误
    showError('request_error', res.msg || '请求失败')
    return Promise.reject(new Error(res.msg || '请求失败'))
  },
  (error) => {
    // 网络错误或请求超时
    if (error.code === 'ECONNABORTED' || error.message.includes('timeout')) {
      showError('network_timeout', '网络异常，请稍后重试')
    } else if (error.response) {
      // 服务器返回错误状态码
      const status = error.response.status
      // 后端在 401/429 等场景会同时给出真实状态码 + 业务 msg，优先展示后端文案
      const serverMsg = error.response.data && error.response.data.msg
      if (status === 401) {
        const userStore = useUserStore()
        userStore.clearToken()
        router.push('/login')
        showError('auth_expired', '登录已过期，请重新登录')
      } else if (status === 403) {
        showError('no_permission', serverMsg || '无权限访问')
      } else if (status === 404) {
        // 404错误使用节流，避免频繁弹窗
        showError('resource_not_found', serverMsg || '请求资源不存在')
      } else if (status === 429) {
        showError('rate_limited', serverMsg || '操作太频繁，请稍后再试')
      } else {
        showError('server_error', serverMsg || '服务器异常，请稍后重试')
      }
    } else {
      showError('network_error', '网络异常，请检查网络连接')
    }
    return Promise.reject(error)
  }
)

export default request
