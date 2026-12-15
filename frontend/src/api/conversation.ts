import type { PageResult } from '@/types/common'
import type {
  Conversation,
  ConversationPayload,
  ConversationQueryParams,
  ConversationUpdatePayload,
} from '@/types/chat'

import { del, get, patch, post } from './http'

/** 新建会话（POST /conversations） */
export function createConversation(payload: ConversationPayload = {}): Promise<Conversation> {
  return post<Conversation>('/conversations', payload)
}

/** 我的会话列表（GET /conversations） */
export function listConversations(
  params: ConversationQueryParams = {},
): Promise<PageResult<Conversation>> {
  return get<PageResult<Conversation>>('/conversations', { params })
}

/** 会话详情（GET /conversations/{id}） */
export function getConversation(conversationId: number): Promise<Conversation> {
  return get<Conversation>(`/conversations/${conversationId}`)
}

/** 更新会话（PATCH /conversations/{id}） */
export function updateConversation(
  conversationId: number,
  payload: ConversationUpdatePayload,
): Promise<Conversation> {
  return patch<Conversation>(`/conversations/${conversationId}`, payload)
}

/** 删除会话（DELETE /conversations/{id}） */
export function deleteConversation(conversationId: number): Promise<null> {
  return del<null>(`/conversations/${conversationId}`)
}
