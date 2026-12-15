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

/** 当前高亮菜单项 */
const activeMenu = computed<string>(() => route.path)

/** 顶部页面标题 */
const pageTitle = computed<string>(() => (route.meta.title as string | undefined) ?? '')

/** 退出登录 */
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

/** 返回用户端 */
function backToUserSide(): void {
  void router.push('/chat')
}

onMounted(() => {
  if (window.innerWidth < 768 && !appStore.sidebarCollapsed) {
    appStore.setCollapsed(true)
  }
})
</script>

<template>
  <el-container class="admin-layout">
    <el-aside :width="asideWidth" class="admin-aside">
      <div class="brand">管理后台</div>
      <el-menu
        :default-active="activeMenu"
        :collapse="appStore.sidebarCollapsed"
        :collapse-transition="false"
        router
        class="admin-menu"
      >
        <el-menu-item index="/admin">数据看板</el-menu-item>
        <el-menu-item index="/admin/counselors">咨询师管理</el-menu-item>
        <el-menu-item index="/admin/students">学生管理</el-menu-item>
        <el-menu-item index="/admin/resources">资源管理</el-menu-item>
        <el-menu-item index="/admin/conversations">对话记录</el-menu-item>
        <el-menu-item index="/admin/emotion-archive">情绪档案</el-menu-item>
        <el-menu-item index="/chat">返回用户端</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container class="admin-body">
      <el-header class="admin-header">
        <div class="header-left">
          <el-button class="sidebar-toggle" text @click="appStore.toggleSidebar()">菜单</el-button>
          <span class="page-title">{{ pageTitle }}</span>
        </div>
        <div class="header-right">
          <el-tag type="warning" size="small">管理员</el-tag>
          <span class="nickname">{{ authStore.displayName }}</span>
          <el-button text type="primary" @click="backToUserSide">用户端</el-button>
          <el-button text type="danger" @click="handleLogout">退出登录</el-button>
        </div>
      </el-header>

      <el-main class="admin-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.admin-layout {
  height: 100vh;
  overflow: hidden;
}

.admin-aside {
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
  color: var(--el-color-warning);
  white-space: nowrap;
  overflow: hidden;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.admin-menu {
  flex: 1;
  border-right: none;
}

.admin-body {
  min-width: 0;
}

.admin-header {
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

.sidebar-toggle {
  display: none;
}

.admin-main {
  padding: 16px;
  overflow-y: auto;
  background-color: var(--el-bg-color-page);
}

@media (max-width: 768px) {
  .sidebar-toggle {
    display: inline-flex;
  }

  .admin-header {
    padding: 0 12px;
  }

  .nickname {
    display: none;
  }

  .admin-main {
    padding: 12px;
  }
}
</style>
