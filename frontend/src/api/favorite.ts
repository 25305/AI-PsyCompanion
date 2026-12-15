import type { PageResult } from '@/types/common'
import type { Favorite, FavoritePayload, FavoriteQueryParams } from '@/types/resource'

import { del, get, post } from './http'

/** 我的收藏列表（GET /favorites） */
export function listFavorites(params: FavoriteQueryParams = {}): Promise<PageResult<Favorite>> {
  return get<PageResult<Favorite>>('/favorites', { params })
}

/** 添加收藏（POST /favorites） */
export function createFavorite(payload: FavoritePayload): Promise<Favorite> {
  return post<Favorite>('/favorites', payload)
}

/** 取消收藏（DELETE /favorites/{id}） */
export function deleteFavorite(favoriteId: number): Promise<null> {
  return del<null>(`/favorites/${favoriteId}`)
}
