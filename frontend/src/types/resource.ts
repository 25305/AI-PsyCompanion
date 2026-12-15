import type { PageQuery } from './common'

/** 资源类型：文章 / 视频 / 音频 / 课程 */
export type ResourceType = 'article' | 'video' | 'audio' | 'course'

/** 心理资源（后端 ResourceOut） */
export interface Resource {
  id: number
  title: string
  category: string
  type: string
  summary?: string | null
  content?: string | null
  coverUrl?: string | null
  url?: string | null
  duration: number
  tags?: string | null
  viewCount: number
  status: number
  createdAt?: string | null
  updatedAt?: string | null
}

/** 资源列表查询参数 */
export interface ResourceQueryParams extends PageQuery {
  category?: string
  keyword?: string
}

/** 收藏对象类型（后端 FavoriteCreate.targetType） */
export type FavoriteTargetType = 'resource' | 'message' | 'knowledge'

/** 收藏记录（后端 FavoriteOut） */
export interface Favorite {
  id: number
  userId: number
  targetType: string
  targetId: number
  title: string
  content?: string | null
  remark?: string | null
  createdAt?: string | null
  updatedAt?: string | null
}

/** 新增收藏请求体（后端 FavoriteCreate） */
export interface FavoritePayload {
  targetType: FavoriteTargetType
  targetId: number
  title: string
  content?: string
  remark?: string
}

/** 收藏列表查询参数 */
export interface FavoriteQueryParams extends PageQuery {
  targetType?: FavoriteTargetType
}
