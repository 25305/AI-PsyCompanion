<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'

import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const appStore = useAppStore()
const authStore = useAuthStore()

/** 侧边栏宽度随折叠状态变化 */
const asideWidth = computed<string>(() => (appStore.sidebarCollapsed ? '64px' : '200px'))

/** 当前高亮菜单项：日记的新建/编辑都归到日记列表 */
const activeMenu = computed<string>(() => {
  if (route.path.startsWith('/diary')) return '/diary'
  return route.path
})

/** 顶部页面标题 */
const pageTitle = computed<string>(() => (route.meta.title as string | undefined) ?? '')

/** 角色标签文案 */
const roleLabel = computed<string>(() => {
  switch (authStore.role) {
    case 'admin':
      return '管理员'
    case 'counselor':
      return '咨询师'
    default:
      return '学生'
  }
})

/** 角色标签配色 */
const roleTagType = computed<'success' | 'warning' | 'info'>(() => {
  switch (authStore.role) {
    case 'admin':
      return 'warning'
    case 'counselor':
      return 'success'
    default:
      return 'info'
  }
})

/** 退出登录：确认后清状态并回登录页 */
async function handleLogout(): Promise<void> {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      type: 'warning',
      confirmButtonText: '退出登录',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  await authStore.logout()
  await router.replace('/login')
}

/** 进入管理后台 */
function goAdmin(): void {
  void router.push('/admin')
}

// 小屏默认收起侧边栏，把空间留给内容区
onMounted(() => {
  if (window.innerWidth < 768 && !appStore.sidebarCollapsed) {
    appStore.setCollapsed(true)
  }
})
</script>

<template>
  <el-container class="user-layout">
    <el-aside :width="asideWidth" class="user-aside">
      <div class="brand">心屿陪伴</div>
      <el-menu
        :default-active="activeMenu"
        :collapse="appStore.sidebarCollapsed"
        :collapse-transition="false"
        router
        class="user-menu"
      >
        <el-menu-item index="/chat">对话陪伴</el-menu-item>
        <el-menu-item index="/history">历史会话</el-menu-item>
        <el-menu-item index="/diary">情绪日记</el-menu-item>
        <el-menu-item index="/emotion-trend">情绪趋势</el-menu-item>
        <el-menu-item index="/exercise">放松练习</el-menu-item>
        <el-menu-item index="/favorites">我的收藏</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container class="user-body">
      <el-header class="user-header">
        <div class="header-left">
          <el-button class="sidebar-toggle" text @click="appStore.toggleSidebar()">菜单</el-button>
          <span class="page-title">{{ pageTitle }}</span>
        </div>
        <div class="header-right">
          <el-tag :type="roleTagType" size="small">{{ roleLabel }}</el-tag>
          <span class="nickname">{{ authStore.displayName }}</span>
          <el-button v-if="authStore.isAdmin" text type="primary" @click="goAdmin">
            管理后台
          </el-button>
          <el-button text type="danger" @click="handleLogout">退出登录</el-button>
        </div>
      </el-header>

      <el-main class="user-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.user-layout {
  height: 100vh;
  overflow: hidden;
}

.user-aside {
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--el-border-color-light);
  background-color: #ffffff;
  transition: width 0.2s ease;
  overflow: hidden;
}

.brand {
  height: 56px;
  line-height: 56px;
  padding: 0 16px;
  font-size: 16px;
  font-weight: 600;
  color: var(--el-color-primary);
  white-space: nowrap;
  overflow: hidden;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.user-menu {
  flex: 1;
  border-right: none;
}

.user-body {
  min-width: 0;
}

.user-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  background-color: #ffffff;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.page-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
}

.nickname {
  font-size: 14px;
  color: var(--el-text-color-regular);
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 桌面端隐藏折叠按钮 */
.sidebar-toggle {
  display: none;
}

.user-main {
  padding: 16px;
  overflow-y: auto;
  background-color: var(--el-bg-color-page);
}

@media (max-width: 768px) {
  .sidebar-toggle {
    display: inline-flex;
  }

  .user-header {
    padding: 0 12px;
  }

  .nickname {
    display: none;
  }

  .user-main {
    padding: 12px;
  }
}
</style>
