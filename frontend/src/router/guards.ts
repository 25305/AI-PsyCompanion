import { ElMessage } from 'element-plus'
import type { Router } from 'vue-router'

import { useAuthStore } from '@/stores/auth'
import { clearAuth } from '@/utils/auth'

const APP_TITLE = import.meta.env.VITE_APP_TITLE || 'AI 心理咨询与情感陪伴助手'
const LOGIN_PATH = '/login'

/** 清空本地登录态（不调用后端接口，用于令牌失效场景） */
function resetAuth(authStore: ReturnType<typeof useAuthStore>): void {
  authStore.token = null
  authStore.user = null
  clearAuth()
}

/**
 * 注册全局路由守卫：
 * 1. 未登录访问受保护页面 → 跳登录页并带上 redirect
 * 2. 已登录访问登录/注册页 → 跳对话页
 * 3. 角色不匹配 → 跳对话页并提示
 * 4. 有令牌但无用户缓存 → 拉取当前用户，失败则清登录态
 */
export function setupRouterGuards(router: Router): void {
  router.beforeEach(async (to) => {
    const authStore = useAuthStore()

    // 已登录用户不再进入登录/注册页
    if (authStore.isLoggedIn && (to.path === LOGIN_PATH || to.path === '/register')) {
      return { path: '/chat' }
    }

    // 免登录页面直接放行
    if (to.meta.public) {
      return true
    }

    // 未登录：跳登录页并记录来源
    if (!authStore.isLoggedIn) {
      return { path: LOGIN_PATH, query: { redirect: to.fullPath } }
    }

    // 有令牌但没有用户信息：补拉一次
    if (!authStore.user) {
      try {
        await authStore.fetchMe()
      } catch {
        resetAuth(authStore)
        ElMessage.error('登录状态已失效，请重新登录')
        return { path: LOGIN_PATH, query: { redirect: to.fullPath } }
      }
    }

    // 角色校验
    const roles = to.meta.roles
    if (roles && roles.length > 0 && !roles.includes(authStore.role)) {
      ElMessage.warning('没有权限访问该页面')
      return { path: '/chat' }
    }

    return true
  })

  // 统一设置浏览器标题
  router.afterEach((to) => {
    document.title = to.meta.title ? `${to.meta.title} - ${APP_TITLE}` : APP_TITLE
  })
}
