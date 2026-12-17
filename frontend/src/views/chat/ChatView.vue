<script setup lang="ts">
/**
 * AI 对话页：左侧会话列表，右侧消息流。
 * 支持流式回复、工具状态、知识库引用、停止生成与重新生成。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useChatStore } from '@/stores/chat'
import { createConversation } from '@/api/conversation'
import { createFavorite } from '@/api/favorite'
import { revokeVoiceUrl, synthesizeMessageVoice } from '@/api/voice'
import type { ChatMessage, RefItem } from '@/types/chat'
import MessageBubble from '@/components/chat/MessageBubble.vue'
import ChatInput from '@/components/chat/ChatInput.vue'
import ToolStatus from '@/components/chat/ToolStatus.vue'
import ReferenceCard from '@/components/chat/ReferenceCard.vue'
import AudioPlayer from '@/components/chat/AudioPlayer.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import { formatRelativeTime, truncate } from '@/utils/format'

const chatStore = useChatStore()
const route = useRoute()
const router = useRouter()

const input = ref('')
const scrollRef = ref<HTMLDivElement | null>(null)

/** 移动端会话列表抽屉开关（桌面端固定展示，不受此状态影响） */
const mobileConvOpen = ref(false)

/** 语音播报弹窗与状态 */
const voiceVisible = ref(false)
const voiceLoadingId = ref<number | null>(null)
const voiceUrl = ref<string | null>(null)
const voiceTitle = ref('语音播报')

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

/** 仅最后一条已完成且有内容的 AI 回复允许“重新生成” */
function canRegenerate(index: number, message: ChatMessage): boolean {
  return (
    message.role === 'assistant' &&
    !chatStore.streaming &&
    index === chatStore.messages.length - 1 &&
    message.content.trim().length > 0
  )
}

/** 重新生成最后一轮 AI 回复 */
async function onRegenerate(): Promise<void> {
  if (chatStore.streaming) return
  try {
    await chatStore.regenerate()
    await nextTick()
    scrollToBottom()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '重新生成失败')
  } finally {
    void refreshConversations()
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
  mobileConvOpen.value = false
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
  mobileConvOpen.value = false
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

/** 语音播报：请求后端合成 MP3，成功后在弹窗中播放 */
async function onPlay(message: ChatMessage): Promise<void> {
  const text = (message.content || '').trim()
  if (!text) {
    ElMessage.warning('该消息暂无内容可播报')
    return
  }
  if (voiceLoadingId.value !== null) {
    return
  }
  voiceLoadingId.value = message.id
  try {
    const url = await synthesizeMessageVoice(message.id > 0 ? message.id : 0, text)
    revokeVoiceUrl(voiceUrl.value)
    voiceUrl.value = url
    voiceTitle.value = truncate(text, 24) || '语音播报'
    voiceVisible.value = true
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '语音播放失败，请稍后重试')
  } finally {
    voiceLoadingId.value = null
  }
}

/** 关闭语音弹窗时释放 ObjectURL */
function onVoiceDialogClose(): void {
  voiceVisible.value = false
  revokeVoiceUrl(voiceUrl.value)
  voiceUrl.value = null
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

onBeforeUnmount(() => {
  revokeVoiceUrl(voiceUrl.value)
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
    <!-- 移动端会话抽屉遮罩 -->
    <div
      v-if="mobileConvOpen"
      class="chat-view__mask"
      @click="mobileConvOpen = false"
    />
    <aside class="chat-view__sidebar" :class="{ 'is-open': mobileConvOpen }">
      <div class="chat-view__sidebar-head">
        <span class="chat-view__sidebar-title">我的会话</span>
        <div class="chat-view__sidebar-actions">
          <el-button type="primary" size="small" @click="onNewConversation">新建</el-button>
          <el-button
            class="chat-view__sidebar-close"
            text
            size="small"
            aria-label="关闭会话列表"
            @click="mobileConvOpen = false"
          >
            关闭
          </el-button>
        </div>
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
        <div class="chat-view__heading">
          <el-button
            class="chat-view__conv-toggle"
            size="small"
            @click="mobileConvOpen = true"
          >
            会话列表
          </el-button>
          <div>
            <h2 class="aec-page-title">情绪陪伴对话</h2>
            <p class="aec-page-subtitle">AI 会识别你的情绪并给出陪伴式回应</p>
          </div>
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
          :voice-loading="voiceLoadingId === message.id"
          :can-regenerate="canRegenerate(index, message)"
          @favorite="onFavorite"
          @play="onPlay"
          @regenerate="onRegenerate"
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

    <el-dialog
      v-model="voiceVisible"
      :title="voiceTitle"
      width="420px"
      append-to-body
      @close="onVoiceDialogClose"
    >
      <AudioPlayer v-if="voiceUrl" :src="voiceUrl" autoplay />
    </el-dialog>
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

.chat-view__heading {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  min-width: 0;
}

.chat-view__conv-toggle {
  display: none;
  flex-shrink: 0;
}

.chat-view__sidebar-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.chat-view__sidebar-close {
  display: none;
}

.chat-view__mask {
  display: none;
}

.chat-view__messages {
  flex: 1;
  padding: var(--aec-space-lg);
  overflow-y: auto;
}

/* 移动端：会话列表变为左侧抽屉，聊天主区占满宽度 */
@media (max-width: 768px) {
  .chat-view__conv-toggle {
    display: inline-flex;
  }

  .chat-view__sidebar-close {
    display: inline-flex;
  }

  .chat-view__sidebar {
    position: fixed;
    top: 56px;
    left: 0;
    bottom: 0;
    width: 264px;
    max-width: 82vw;
    z-index: 2001;
    transform: translateX(-100%);
    transition: transform 0.25s ease;
    box-shadow: var(--el-box-shadow);
  }

  .chat-view__sidebar.is-open {
    transform: translateX(0);
  }

  .chat-view__mask {
    display: block;
    position: fixed;
    top: 56px;
    right: 0;
    bottom: 0;
    left: 0;
    z-index: 2000;
    background: rgba(0, 0, 0, 0.35);
  }

  .chat-view__header {
    padding: 10px 12px;
  }

  .chat-view__messages {
    padding: 12px;
  }
}
</style>
