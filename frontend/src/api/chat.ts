import type { PageResult, PageQuery } from '@/types/common'
import type { ChatMessage } from '@/types/chat'

import { get, post } from './http'

/** 环境变量基址（与 axios 实例保持一致） */
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

/**
 * 流式对话地址（SSE）。
 * 后端：POST /chat/stream，事件名 delta / tool / ref / done / error。
 * 直接拼接完整路径，交由 fetch 发起，不经过 axios 实例。
 */
export const chatStreamUrl = `${API_BASE_URL}/chat/stream`

/** 历史消息列表（GET /conversations/{id}/messages） */
export function listMessages(
  conversationId: number,
  params: PageQuery = {},
): Promise<PageResult<ChatMessage>> {
  return get<PageResult<ChatMessage>>(`/conversations/${conversationId}/messages`, { params })
}

/** 追加一条用户消息（POST /conversations/{id}/messages） */
export function sendMessage(
  conversationId: number,
  payload: { content: string; role?: string },
): Promise<ChatMessage> {
  return post<ChatMessage>(`/conversations/${conversationId}/messages`, payload)
}

/** 停止生成（POST /chat/stop） */
export function stopChat(conversationId: number): Promise<{ stopped: boolean }> {
  return post<{ stopped: boolean }>('/chat/stop', { conversationId })
}
