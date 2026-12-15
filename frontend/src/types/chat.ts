import type { PageQuery } from './common'

/** 会话类型：normal 普通陪伴 / counseling 咨询 */
export type ConversationType = 'normal' | 'counseling'

/** 会话信息（后端 ConversationOut） */
export interface Conversation {
  id: number
  userId: number
  counselorId?: number | null
  title: string
  type: string
  status: number
  summary?: string | null
  messageCount: number
  lastMessageAt?: string | null
  createdAt?: string | null
  updatedAt?: string | null
}

/** 新建会话请求体（后端 ConversationCreate） */
export interface ConversationPayload {
  title?: string
  counselorId?: number
  type?: ConversationType
}

/** 更新会话请求体（后端 ConversationUpdate） */
export interface ConversationUpdatePayload {
  title?: string
  status?: number
  summary?: string
}

/** 会话列表查询参数 */
export interface ConversationQueryParams extends PageQuery {
  keyword?: string
}

/** 消息角色 */
export type MessageRole = 'user' | 'assistant' | 'system'

/** 消息（后端 MessageOut） */
export interface ChatMessage {
  id: number
  conversationId: number
  role: MessageRole
  content: string
  emotion?: string | null
  riskLevel?: string | null
  tokens: number
  createdAt?: string | null
}

/** SSE: 增量文本事件（event: delta） */
export interface DeltaEvent {
  content: string
}

/** SSE: 工具调用事件（event: tool） */
export interface ToolEvent {
  name: string
  status: 'running' | 'success' | 'failed'
  message: string
}

/** 工具调用状态项（与 ToolEvent 同构，供 UI 组件复用） */
export type ToolStatus = ToolEvent

/** SSE: 知识库引用项 */
export interface RefItem {
  title: string
  content: string
  score: number
  source: string
}

/** SSE: 生成结束事件（event: done） */
export interface DoneEvent {
  conversationId: number
  messageId: number
}

/** SSE: 错误事件（event: error） */
export interface ErrorEvent {
  code: number
  message: string
}

/** 发起流式对话的请求体（后端 ChatStreamRequest） */
export interface ChatStreamPayload {
  conversationId?: number
  content: string
}
