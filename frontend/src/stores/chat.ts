import { defineStore } from 'pinia'
import { ElMessage } from 'element-plus'

import { chatStreamUrl, listMessages, stopChat } from '@/api/chat'
import {
  createConversation as createConversationApi,
  listConversations,
} from '@/api/conversation'
import type {
  ChatMessage,
  ChatStreamPayload,
  Conversation,
  ConversationPayload,
  DeltaEvent,
  DoneEvent,
  ErrorEvent,
  RefItem,
  ToolStatus,
} from '@/types/chat'
import { getToken } from '@/utils/auth'
import { createSSEStream } from '@/utils/sse'
import type { SSEStreamController } from '@/utils/sse'

interface ChatState {
  conversations: Conversation[]
  currentConversationId: number | null
  messages: ChatMessage[]
  streaming: boolean
  toolStatus: ToolStatus[]
  references: RefItem[]
}

// 当前进行中的流式连接（不放 state，避免被响应式包装）
let activeStream: SSEStreamController | null = null

/** 把后端工具结果摘要成一行提示文案 */
function describeToolResult(result: unknown): string {
  if (result === null || result === undefined) return '执行完成'
  if (typeof result === 'string') return result
  return '执行完成'
}

export const useChatStore = defineStore('chat', {
  state: (): ChatState => ({
    conversations: [],
    currentConversationId: null,
    messages: [],
    streaming: false,
    toolStatus: [],
    references: [],
  }),

  getters: {
    /** 当前会话对象 */
    currentConversation(state): Conversation | null {
      return state.conversations.find((item) => item.id === state.currentConversationId) ?? null
    },
  },

  actions: {
    /** 加载会话列表 */
    async loadConversations(): Promise<void> {
      const result = await listConversations({ page: 1, pageSize: 50 })
      this.conversations = result.list
    },

    /** 新建会话并切换过去 */
    async createConversation(payload: ConversationPayload = {}): Promise<Conversation> {
      const conversation = await createConversationApi(payload)
      this.conversations.unshift(conversation)
      this.currentConversationId = conversation.id
      this.messages = []
      this.toolStatus = []
      this.references = []
      return conversation
    },

    /** 切换会话，默认同时加载历史消息 */
    async selectConversation(
      conversationId: number,
      options: { loadMessages?: boolean } = {},
    ): Promise<void> {
      this.stopLocalStream()
      this.currentConversationId = conversationId
      this.messages = []
      this.toolStatus = []
      this.references = []
      if (options.loadMessages !== false) {
        await this.loadMessages(conversationId)
      }
    },

    /** 加载指定会话的历史消息 */
    async loadMessages(conversationId: number): Promise<void> {
      const result = await listMessages(conversationId, { page: 1, pageSize: 100 })
      this.messages = result.list
    },

    /** 发起流式对话，逐字追加到消息列表 */
    async sendStream(content: string): Promise<void> {
      const text = content.trim()
      if (!text || this.streaming) return

      this.toolStatus = []
      this.references = []

      const conversationId = this.currentConversationId ?? undefined
      this.appendUserMessage(text, conversationId ?? 0)
      this.startAssistantStream(text, conversationId)
    },

    /**
     * 基于上一轮用户提问重新生成 AI 回复（任务 2-03）。
     * 保留原用户气泡，仅替换最后一条助手回复；复用 /chat/stream，
     * 后端会追加新一轮消息，待后端提供专用 regenerate 端点后可无缝切换。
     */
    async regenerate(): Promise<void> {
      if (this.streaming) return

      const assistantIndex = this.findLastAssistantIndex()
      if (assistantIndex === -1) {
        ElMessage.warning('暂无可重新生成的回复')
        return
      }

      let userText = ''
      for (let i = assistantIndex - 1; i >= 0; i--) {
        if (this.messages[i].role === 'user') {
          userText = this.messages[i].content
          break
        }
      }
      if (!userText.trim()) {
        ElMessage.warning('没有找到对应的用户提问，无法重新生成')
        return
      }

      // 移除旧的助手回复与过程状态，沿用当前会话重新请求
      this.messages.splice(assistantIndex, 1)
      this.toolStatus = []
      this.references = []
      const conversationId = this.currentConversationId ?? undefined
      this.startAssistantStream(userText.trim(), conversationId)
    },

    /** 追加一条本地用户消息 */
    appendUserMessage(text: string, conversationId: number): void {
      this.messages.push({
        id: -Date.now(),
        conversationId,
        role: 'user',
        content: text,
        tokens: 0,
        createdAt: new Date().toISOString(),
      })
    },

    /** 追加助手占位消息并启动 SSE 流式接收 */
    startAssistantStream(text: string, conversationId?: number): void {
      this.streaming = true
      const timestamp = new Date().toISOString()

      // AI 回复占位，后续按 delta 追加
      this.messages.push({
        id: -(Date.now() + 1),
        conversationId: conversationId ?? 0,
        role: 'assistant',
        content: '',
        tokens: 0,
        createdAt: timestamp,
      })
      const assistantIndex = this.messages.length - 1

      const body: ChatStreamPayload = { conversationId, content: text }
      const token = getToken()

      activeStream = createSSEStream({
        url: chatStreamUrl,
        body,
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        onEvent: (event: string, data: unknown) => {
          this.handleStreamEvent(event, data, assistantIndex)
        },
        onError: (error: Error) => {
          this.streaming = false
          activeStream = null
          ElMessage.error(error.message || '对话生成失败')
        },
        onDone: () => {
          this.streaming = false
          activeStream = null
          void this.loadConversations()
        },
      })
    },

    /** 查找最后一条助手消息的下标，不存在时返回 -1 */
    findLastAssistantIndex(): number {
      for (let i = this.messages.length - 1; i >= 0; i--) {
        if (this.messages[i].role === 'assistant') return i
      }
      return -1
    },

    /** 停止生成 */
    async stopStream(): Promise<void> {
      const conversationId = this.currentConversationId
      this.stopLocalStream()
      if (!conversationId) return
      try {
        await stopChat(conversationId)
      } catch {
        // 无生成中的回复时后端返回业务错误，忽略即可
      }
    },

    /** 仅中断本地流（切换会话时使用） */
    stopLocalStream(): void {
      if (activeStream) {
        activeStream.abort()
        activeStream = null
      }
      this.streaming = false
    },

    /** 分发 SSE 事件 */
    handleStreamEvent(event: string, data: unknown, assistantIndex: number): void {
      if (event === 'delta') {
        const payload = data as DeltaEvent
        const target = this.messages[assistantIndex]
        if (target) target.content += payload.content ?? ''
        return
      }

      if (event === 'tool') {
        const payload = data as { name?: string; result?: unknown }
        this.toolStatus.push({
          name: payload.name ?? '工具',
          status: 'success',
          message: describeToolResult(payload.result),
        })
        return
      }

      if (event === 'ref') {
        const payload = data as { items?: RefItem[] }
        const items = Array.isArray(payload.items) ? payload.items : []
        this.references = items.map((item) => ({ ...item, source: item.source || '知识库' }))
        return
      }

      if (event === 'done') {
        const payload = data as DoneEvent
        if (payload.conversationId) {
          this.currentConversationId = payload.conversationId
        }
        const target = this.messages[assistantIndex]
        if (target && payload.messageId) {
          target.id = payload.messageId
        }
        this.streaming = false
        return
      }

      if (event === 'error') {
        const payload = data as ErrorEvent
        const target = this.messages[assistantIndex]
        // 未产出内容时移除空的助手占位消息
        if (target && !target.content) {
          this.messages.splice(assistantIndex, 1)
        }
        this.streaming = false
        ElMessage.error(payload.message || '生成失败，请稍后重试')
      }
    },
  },
})
