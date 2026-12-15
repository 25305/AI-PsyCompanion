import { defineStore } from 'pinia'

// 侧边栏折叠状态持久化键
const COLLAPSED_KEY = 'aec_sidebar_collapsed'

function readCollapsed(): boolean {
  return localStorage.getItem(COLLAPSED_KEY) === '1'
}

interface AppState {
  sidebarCollapsed: boolean
}

export const useAppStore = defineStore('app', {
  state: (): AppState => ({
    sidebarCollapsed: readCollapsed(),
  }),

  actions: {
    /** 切换侧边栏折叠状态 */
    toggleSidebar(): void {
      this.setCollapsed(!this.sidebarCollapsed)
    },

    /** 设置侧边栏折叠状态并持久化 */
    setCollapsed(collapsed: boolean): void {
      this.sidebarCollapsed = collapsed
      localStorage.setItem(COLLAPSED_KEY, collapsed ? '1' : '0')
    },
  },
})
