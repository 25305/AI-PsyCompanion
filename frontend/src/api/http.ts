import axios, { AxiosError } from 'axios'
import type { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios'
import { ElMessage } from 'element-plus'

import type { ApiResponse } from '@/types/common'
import { clearAuth, getToken } from '@/utils/auth'

/** 鉴权失效业务码（后端 AuthError.code） */
const UNAUTHORIZED_CODE = 40101

/** 清理登录态并跳转登录页（使用 location 跳转，避免与 router 循环依赖） */
function redirectToLogin(): void {
  clearAuth()
  const current = `${window.location.pathname}${window.location.search}`
  if (current.startsWith('/login')) return
  window.location.href = `/login?redirect=${encodeURIComponent(current)}`
}

/** Axios 实例：基址取环境变量，统一 30s 超时 */
export const http: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截：注入 Bearer 令牌
http.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：HTTP 2xx 时拆出统一响应体，code !== 0 视为业务失败
http.interceptors.response.use(
  (response: AxiosResponse<ApiResponse<unknown>>) => {
    const payload = response.data
    if (!payload || typeof payload.code !== 'number') {
      // 非标准响应（如文件流），原样返回
      return payload as unknown as AxiosResponse
    }
    if (payload.code !== 0) {
      const message = payload.message || '请求失败'
      if (payload.code === UNAUTHORIZED_CODE) {
        redirectToLogin()
      }
      ElMessage.error(message)
      return Promise.reject(new Error(message)) as unknown as AxiosResponse
    }
    return payload.data as unknown as AxiosResponse
  },
  (error: unknown) => {
    const axiosError = error as AxiosError<ApiResponse<unknown>>
    const status = axiosError.response?.status
    const body = axiosError.response?.data
    const bizCode = body && typeof body.code === 'number' ? body.code : undefined

    let message = body?.message || axiosError.message || '网络请求失败'
    if (status === 401 || bizCode === UNAUTHORIZED_CODE) {
      message = body?.message || '登录状态已失效，请重新登录'
      redirectToLogin()
    }
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  },
)

/** GET 请求，返回业务 data */
export function get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  return http.get(url, config) as unknown as Promise<T>
}

/** POST 请求，返回业务 data */
export function post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  return http.post(url, data, config) as unknown as Promise<T>
}

/** PUT 请求，返回业务 data */
export function put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  return http.put(url, data, config) as unknown as Promise<T>
}

/** PATCH 请求，返回业务 data */
export function patch<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T> {
  return http.patch(url, data, config) as unknown as Promise<T>
}

/** DELETE 请求，返回业务 data */
export function del<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
  return http.delete(url, config) as unknown as Promise<T>
}

export default http
