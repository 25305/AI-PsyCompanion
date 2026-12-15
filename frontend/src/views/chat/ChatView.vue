<script setup lang="ts">
/**
 * AI 对话页：左侧会话列表，右侧消息流。
 * 支持流式回复、工具状态、知识库引用与停止生成。
 */
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useChatStore } from '@/stores/chat'
import { createConversation } from '@/api/conversation'
import { createFavorite } from '@/api/favorite'
import type { ChatMessage, RefItem } from '@/types/chat'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import ToolStatus from '@/components/chat/ToolStatus.vue'
import ReferenceCard from '@/components/chat/ReferenceCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatRelativeTime, truncate } from '@/utils/format'

const chatStore = useChatStore()
const route = useRoute()
const router = useRouter()

const input = ref('')
const scrollRef = ref<HTMLDivElement | null>(null)

/** 是否正在生成 */
const streaming = computed(() => chatStore.streaming)

/** 滚动到底部 */
function scrollToBottom(): void {
  const el = scrollRef.value
  if (el) {
    el.scrollTop = el.scrollHeight
  }
}

/** 发送消息 */
async function onSend(): Promise<void> {
  const text = input.value.trim()
  if (!text || chatStore.streaming) {
    return
  }
  input.value = ''
  try {
    await chatStore.sendStream(text)
    scrollToBottom()
  } catch (error) {
    ElMessage.error(
      error instanceof Error ? error.message : '对话服务暂不可用，请检查后端模型配置后重试'
    )
  } finally {
    void refreshConversations()
  }
}

/** 停止生成 */
async function onStop(): Promise<void> {
  try {
    await chatStore.stopStream()
    ElMessage.info('已停止生成')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '停止生成失败')
  }
}

/** 刷新会话列表（不阻塞主流程） */
async function refreshConversations(): Promise<void> {
  try {
    await chatStore.loadConversations()
  } catch {
    // 会话列表刷新失败不阻断消息流
  }
}

/** 新建会话 */
async function onNewConversation(): Promise<void> {
  try {
    const conversation = await createConversation({ title: '新的对话' })
    await refreshConversations()
    if (conversation) {
      await chatStore.selectConversation(conversation.id)
      await router.replace({ path: '/chat', query: { conversationId: String(conversation.id) } })
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '新建会话失败')
  }
}

/** 切换会话 */
async function onSelectConversation(id: number): Promise<void> {
  if (chatStore.currentConversationId === id) {
    return
  }
  try {
    await chatStore.selectConversation(id)
    await router.replace({ path: '/chat', query: { conversationId: String(id) } })
    await nextTick()
    scrollToBottom()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '会话加载失败')
  }
}

/** 收藏消息 */
async function onFavorite(message: ChatMessage): Promise<void> {
  const targetId = Number(message.id) || 0
  if (!targetId) {
    ElMessage.warning('该消息尚未入库，暂不能收藏')
    return
  }
  try {
    await createFavorite({
      targetType: 'message',
      targetId,
      title: truncate(message.content, 40),
      content: message.content
    })
    ElMessage.success('已收藏')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '收藏失败')
  }
}

/** 语音播报 */
function onPlay(): void {
  ElMessage.info('语音播报需先在服务端配置语音合成服务')
}

/** 查看引用详情 */
function onSelectReference(item: RefItem): void {
  void ElMessageBox.alert(truncate(item.content, 300), item.title || '参考来源', {
    confirmButtonText: '知道了'
  })
}

/** 会话时间文案 */
function conversationTime(value: string | null | undefined): string {
  return value ? formatRelativeTime(value) : ''
}

onMounted(async () => {
  await refreshConversations()
  const queryId = Number(route.query.conversationId)
  if (queryId) {
    await onSelectConversation(queryId)
  }
})

watch(
  () => chatStore.messages,
  () => {
    void nextTick(scrollToBottom)
  },
  { deep: true }
)
</script>

<template>
  <div class="chat-view">
    <aside class="chat-view__sidebar">
      <div class="chat-view__sidebar-head">
        <span class="chat-view__sidebar-title">我的会话</span>
        <el-button type="primary" size="small" @click="onNewConversation">新建</el-button>
      </div>

      <ul class="chat-view__conversation-list">
        <li
          v-for="item in chatStore.conversations"
          :key="item.id"
          class="chat-view__conversation"
          :class="{ 'is-active': chatStore.currentConversationId === item.id }"
          @click="onSelectConversation(item.id)"
        >
          <div class="chat-view__conversation-title">{{ item.title }}</div>
          <div class="chat-view__conversation-meta">
            <span>{{ item.messageCount }} 条消息</span>
            <span>{{ conversationTime(item.lastMessageAt) }}</span>
          </div>
        </li>
      </ul>

      <div v-if="chatStore.conversations.length === 0" class="chat-view__sidebar-empty">
        暂无会话，点击「新建」开始
      </div>

      <div class="chat-view__sidebar-foot">
        <el-button link type="primary" @click="router.push('/history')">查看会话历史</el-button>
      </div>
    </aside>

    <section class="chat-view__main">
      <header class="chat-view__header">
        <div>
          <h2 class="aec-page-title">情绪陪伴对话</h2>
          <p class="aec-page-subtitle">AI 会识别你的情绪并给出陪伴式回应</p>
        </div>
        <el-tag v-if="streaming" type="primary" effect="plain">正在生成…</el-tag>
      </header>

      <div ref="scrollRef" class="chat-view__messages">
        <EmptyState
          v-if="chatStore.messages.length === 0"
          description="从「最近有点焦虑，想找人聊聊」开始吧"
        />

        <MessageBubble
          v-for="(message, index) in chatStore.messages"
          :key="message.id || index"
          :message="message"
          :streaming="streaming && index === chatStore.messages.length - 1 && message.role === 'assistant'"
          @favorite="onFavorite"
          @play="onPlay"
        />

        <ToolStatus v-if="chatStore.toolStatus.length > 0" :tools="chatStore.toolStatus" />
        <ReferenceCard
          v-if="chatStore.references.length > 0"
          :references="chatStore.references"
          @select="onSelectReference"
        />
      </div>

      <ChatInput
        v-model="input"
        :loading="streaming"
        @send="onSend"
        @stop="onStop"
      />
    </section>
  </div>
</template>

<style scoped>
.chat-view {
  display: flex;
  height: 100%;
  min-height: 560px;
  background: var(--aec-bg);
}

.chat-view__sidebar {
  display: flex;
  flex-direction: column;
  width: 248px;
  flex-shrink: 0;
  background: var(--aec-card-bg);
  border-right: 1px solid var(--aec-border);
}

.chat-view__sidebar-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--aec-space-md);
  border-bottom: 1px solid var(--aec-border);
}

.chat-view__sidebar-title {
  font-weight: 600;
  color: var(--aec-text);
}

.chat-view__conversation-list {
  flex: 1;
  margin: 0;
  padding: var(--aec-space-sm);
  list-style: none;
  overflow-y: auto;
}

.chat-view__conversation {
  padding: var(--aec-space-sm) var(--aec-space-md);
  margin-bottom: var(--aec-space-xs);
  border-radius: var(--aec-radius-sm);
  cursor: pointer;
  transition: background 0.2s ease;
}

.chat-view__conversation:hover {
  background: var(--aec-bg);
}

.chat-view__conversation.is-active {
  background: var(--aec-primary-soft);
}

.chat-view__conversation-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--aec-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-view__conversation-meta {
  display: flex;
  justify-content: space-between;
  gap: var(--aec-space-xs);
  font-size: 11px;
  color: var(--aec-text-secondary);
}

.chat-view__sidebar-empty {
  padding: var(--aec-space-md);
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.chat-view__sidebar-foot {
  padding: var(--aec-space-sm) var(--aec-space-md);
  border-top: 1px solid var(--aec-border);
}

.chat-view__main {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.chat-view__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--aec-space-md);
  padding: var(--aec-space-md) var(--aec-space-lg);
  background: var(--aec-card-bg);
  border-bottom: 1px solid var(--aec-border);
}

.chat-view__messages {
  flex: 1;
  padding: var(--aec-space-lg);
  overflow-y: auto;
}
</style>
