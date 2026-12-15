import type { PageQuery, PageResult } from '@/types/common'
import type { ChatMessage, Conversation } from '@/types/chat'
import type { Resource, ResourceQueryParams } from '@/types/resource'
import type {
  AdminConversationQuery,
  AdminDashboard,
  AdminResourcePayload,
  AdminResourceUpdatePayload,
  AdminStudentQuery,
  Counselor,
  CounselorPayload,
  EmotionArchiveItem,
  EmotionArchiveQuery,
  StudentItem,
} from '@/types/admin'

import { del, get, patch, post, put } from './http'

/** 咨询师列表查询参数 */
export interface AdminCounselorQuery extends PageQuery {
  keyword?: string
}

// ---------------- 咨询师 ----------------
/** 咨询师列表（GET /admin/counselors） */
export function listCounselors(params: AdminCounselorQuery = {}): Promise<PageResult<Counselor>> {
  return get<PageResult<Counselor>>('/admin/counselors', { params })
}

/** 新增咨询师（POST /admin/counselors，userId 必填） */
export function createCounselor(payload: CounselorPayload): Promise<Counselor> {
  return post<Counselor>('/admin/counselors', payload)
}

/** 更新咨询师（PUT /admin/counselors/{id}） */
export function updateCounselor(
  counselorId: number,
  payload: Partial<CounselorPayload>,
): Promise<Counselor> {
  return put<Counselor>(`/admin/counselors/${counselorId}`, payload)
}

/** 删除咨询师（DELETE /admin/counselors/{id}） */
export function deleteCounselor(counselorId: number): Promise<null> {
  return del<null>(`/admin/counselors/${counselorId}`)
}

// ---------------- 学生 ----------------
/** 学生列表（GET /admin/students） */
export function listStudents(params: AdminStudentQuery = {}): Promise<PageResult<StudentItem>> {
  return get<PageResult<StudentItem>>('/admin/students', { params })
}

/** 启用/禁用学生账号（PATCH /admin/students/{id}/status） */
export function updateStudentStatus(userId: number, status: number): Promise<StudentItem> {
  return patch<StudentItem>(`/admin/students/${userId}/status`, { status })
}

// ---------------- 资源 ----------------
/** 资源列表（GET /admin/resources，含未上架） */
export function listAdminResources(
  params: ResourceQueryParams = {},
): Promise<PageResult<Resource>> {
  return get<PageResult<Resource>>('/admin/resources', { params })
}

/** 新增资源（POST /admin/resources） */
export function createResource(payload: AdminResourcePayload): Promise<Resource> {
  return post<Resource>('/admin/resources', payload)
}

/** 更新资源（PUT /admin/resources/{id}） */
export function updateResource(
  resourceId: number,
  payload: AdminResourceUpdatePayload,
): Promise<Resource> {
  return put<Resource>(`/admin/resources/${resourceId}`, payload)
}

/** 删除资源（DELETE /admin/resources/{id}） */
export function deleteResource(resourceId: number): Promise<null> {
  return del<null>(`/admin/resources/${resourceId}`)
}

// ---------------- 会话与消息 ----------------
/** 全平台会话记录（GET /admin/conversations） */
export function listAdminConversations(
  params: AdminConversationQuery = {},
): Promise<PageResult<Conversation>> {
  return get<PageResult<Conversation>>('/admin/conversations', { params })
}

/** 指定会话的消息（GET /admin/conversations/{id}/messages） */
export function listAdminMessages(
  conversationId: number,
  params: PageQuery = {},
): Promise<PageResult<ChatMessage>> {
  return get<PageResult<ChatMessage>>(`/admin/conversations/${conversationId}/messages`, {
    params,
  })
}

// ---------------- 情绪档案 ----------------
/** 情绪档案列表（GET /admin/emotion-archive） */
export function listEmotionArchive(
  params: EmotionArchiveQuery = {},
): Promise<PageResult<EmotionArchiveItem>> {
  return get<PageResult<EmotionArchiveItem>>('/admin/emotion-archive', { params })
}

// ---------------- 数据看板 ----------------
/** 运营概览（GET /admin/dashboard） */
export function getDashboard(): Promise<AdminDashboard> {
  return get<AdminDashboard>('/admin/dashboard')
}
