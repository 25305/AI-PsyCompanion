import type { PageResult } from '@/types/common'
import type { Resource, ResourceQueryParams } from '@/types/resource'

import { get } from './http'

/** 资源列表（GET /resources） */
export function listResources(params: ResourceQueryParams = {}): Promise<PageResult<Resource>> {
  return get<PageResult<Resource>>('/resources', { params })
}

/** 资源详情（GET /resources/{id}） */
export function getResource(resourceId: number): Promise<Resource> {
  return get<Resource>(`/resources/${resourceId}`)
}
