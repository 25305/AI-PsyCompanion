import { defineStore } from 'pinia'

import { getMe, login as loginApi, logout as logoutApi } from '@/api/auth'
import type { LoginPayload, LoginResult, UserInfo, UserRole } from '@/types/auth'
import { clearAuth, getToken, getUserCache, setToken, setUserCache } from '@/utils/auth'

interface AuthState {
  token: string | null
  user: UserInfo | null
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: getToken(),
    user: getUserCache(),
  }),

  getters: {
    /** 是否已登录（以令牌为准） */
    isLoggedIn: (state): boolean => Boolean(state.token),
    /** 当前角色，未登录按 student 处理 */
    role: (state): UserRole => state.user?.role ?? 'student',
    /** 是否管理员 */
    isAdmin: (state): boolean => state.user?.role === 'admin',
    /** 展示用昵称 */
    displayName: (state): string => state.user?.nickname || state.user?.username || '访客',
  },

  actions: {
    /** 写入用户信息并同步本地缓存 */
    setUser(user: UserInfo): void {
      this.user = user
      setUserCache(user)
    },

    /** 登录：成功后落盘令牌与用户缓存 */
    async login(payload: LoginPayload): Promise<LoginResult> {
      const result = await loginApi(payload)
      this.token = result.token
      setToken(result.token)
      this.setUser(result.user)
      return result
    },

    /** 拉取当前登录用户信息 */
    async fetchMe(): Promise<UserInfo> {
      const user = await getMe()
      this.setUser(user)
      return user
    },

    /** 登出：无论接口是否成功都清空本地登录态 */
    async logout(): Promise<void> {
      try {
        if (this.token) {
          await logoutApi()
        }
      } catch {
        // 令牌已失效时接口会返回 401，本地状态仍需清理
      } finally {
        this.token = null
        this.user = null
        clearAuth()
      }
    },
  },
})
