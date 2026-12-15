import type { UserRole } from './auth'

/**
 * 后端统一响应体：{ code, message, data }
 */
export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

/**
 * 后端分页结构：data 为 { list, total, page, pageSize }
 */
export interface PageResult<T> {
  list: T[]
  total: number
  page: number
  pageSize: number
}

/**
 * 分页查询基础参数（后端 query 参数名同为 page / pageSize）
 */
export interface PageQuery {
  page?: number
  pageSize?: number
}

// 路由 meta 类型增强，供 router 与 guards 共用
declare module 'vue-router' {
  interface RouteMeta {
    /** 浏览器标题 */
    title?: string
    /** 是否免登录访问 */
    public?: boolean
    /** 是否需要登录 */
    requiresAuth?: boolean
    /** 允许访问的角色 */
    roles?: UserRole[]
  }
}
