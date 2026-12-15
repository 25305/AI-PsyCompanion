import type { UserInfo } from '@/types/auth'

// localStorage 存储键：统一前缀 aec_
const TOKEN_KEY = 'aec_token'
const USER_KEY = 'aec_user'

/** 读取访问令牌 */
export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

/** 写入访问令牌 */
export function setToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

/** 移除访问令牌 */
export function removeToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}

/** 读取本地缓存的用户信息（用于刷新页面后免接口渲染） */
export function getUserCache(): UserInfo | null {
  const raw = localStorage.getItem(USER_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw) as UserInfo
  } catch {
    localStorage.removeItem(USER_KEY)
    return null
  }
}

/** 写入用户信息缓存 */
export function setUserCache(user: UserInfo): void {
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

/** 清空登录态（令牌 + 用户缓存） */
export function clearAuth(): void {
  removeToken()
  localStorage.removeItem(USER_KEY)
}
