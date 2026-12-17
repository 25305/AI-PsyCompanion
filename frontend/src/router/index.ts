import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

import { setupRouterGuards } from './guards'

// 用户端页面统一开放给三种角色（父级 meta 会被子路由合并继承），管理端仅 admin
const routes: RouteRecordRaw[] = [
  // ---------- 免登录页面 ----------
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { title: '登录', public: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { title: '注册', public: true },
  },

  // ---------- 用户端布局 ----------
  {
    path: '/',
    component: () => import('@/layouts/UserLayout.vue'),
    meta: { requiresAuth: true, roles: ['student', 'counselor', 'admin'] },
    children: [
      // 根路径重定向到对话页
      { path: '', redirect: '/chat' },
      {
        path: 'chat',
        name: 'Chat',
        component: () => import('@/views/chat/ChatView.vue'),
        meta: { title: '对话陪伴' },
      },
      {
        path: 'history',
        name: 'ConversationHistory',
        component: () => import('@/views/chat/ConversationHistoryView.vue'),
        meta: { title: '历史会话' },
      },
      {
        path: 'diary',
        name: 'DiaryList',
        component: () => import('@/views/diary/DiaryListView.vue'),
        meta: { title: '情绪日记' },
      },
      {
        path: 'diary/create',
        name: 'DiaryCreate',
        component: () => import('@/views/diary/DiaryEditView.vue'),
        meta: { title: '写日记' },
      },
      {
        path: 'diary/:id/edit',
        name: 'DiaryEdit',
        component: () => import('@/views/diary/DiaryEditView.vue'),
        meta: { title: '编辑日记' },
      },
      {
        path: 'emotion-trend',
        name: 'EmotionTrend',
        component: () => import('@/views/emotion/EmotionTrendView.vue'),
        meta: { title: '情绪趋势' },
      },
      {
        path: 'exercise',
        name: 'Exercise',
        component: () => import('@/views/exercise/ExerciseView.vue'),
        meta: { title: '放松练习' },
      },
      {
        path: 'favorites',
        name: 'Favorites',
        component: () => import('@/views/favorite/FavoriteView.vue'),
        meta: { title: '我的收藏' },
      },
    ],
  },

  // ---------- 管理端布局 ----------
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAuth: true, roles: ['admin'] },
    children: [
      {
        path: '',
        name: 'AdminDashboard',
        component: () => import('@/views/admin/AdminDashboardView.vue'),
        meta: { title: '数据看板' },
      },
      {
        path: 'counselors',
        name: 'AdminCounselors',
        component: () => import('@/views/admin/CounselorManageView.vue'),
        meta: { title: '咨询师管理' },
      },
      {
        path: 'students',
        name: 'AdminStudents',
        component: () => import('@/views/admin/StudentManageView.vue'),
        meta: { title: '学生管理' },
      },
      {
        path: 'resources',
        name: 'AdminResources',
        component: () => import('@/views/admin/ResourceManageView.vue'),
        meta: { title: '资源管理' },
      },
      {
        path: 'conversations',
        name: 'AdminConversations',
        component: () => import('@/views/admin/ConversationRecordView.vue'),
        meta: { title: '对话记录' },
      },
      {
        path: 'emotion-archive',
        name: 'AdminEmotionArchive',
        component: () => import('@/views/admin/EmotionArchiveView.vue'),
        meta: { title: '情绪档案' },
      },
    ],
  },

  // ---------- 兜底：未匹配路由回到对话页，避免空白页 ----------
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    redirect: '/chat',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

setupRouterGuards(router)

export default router
