<script setup lang="ts">
/**
 * 消息气泡：区分用户与 AI，展示情绪标签、风险提示与操作按钮。
 */
import { computed } from 'vue'
import type { ChatMessage } from '@/types/chat'
import { EMOTION_COLOR_MAP, RISK_LEVEL_MAP } from '@/constants/emotion'
import { formatDateTime } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    message: ChatMessage
    streaming?: boolean
    /** 语音合成中，禁用播报按钮并显示加载 */
    voiceLoading?: boolean
    /** 是否展示“重新生成”（仅最后一条已完成的 AI 回复） */
    canRegenerate?: boolean
  }>(),
  {
    streaming: false,
    voiceLoading: false,
    canRegenerate: false
  }
)

const emit = defineEmits<{
  (e: 'favorite', message: ChatMessage): void
  (e: 'play', message: ChatMessage): void
  (e: 'regenerate', message: ChatMessage): void
}>()

/** 是否为用户消息 */
const isUser = computed(() => props.message.role === 'user')

/** 情绪主题色 */
const emotionColor = computed(() => {
  const emotion = props.message.emotion || ''
  return EMOTION_COLOR_MAP[emotion] || 'var(--aec-primary)'
})

/** 风险等级信息 */
const riskMeta = computed(() => {
  const level = props.message.riskLevel || ''
  return RISK_LEVEL_MAP[level]
})

/** 发送时间文案 */
const timeText = computed(() =>
  props.message.createdAt ? formatDateTime(props.message.createdAt) : ''
)

/** 气泡文本（保留换行，简单渲染 markdown 般的段落） */
const paragraphs = computed(() =>
  (props.message.content || '').split(/\n{2,}/).filter((item) => item.trim().length > 0)
)

function onFavorite(): void {
  emit('favorite', props.message)
}

function onPlay(): void {
  emit('play', props.message)
}

function onRegenerate(): void {
  emit('regenerate', props.message)
}
</script>

<template>
  <div class="message-bubble" :class="isUser ? 'is-user' : 'is-assistant'">
    <div class="message-bubble__avatar">{{ isUser ? '我' : 'AI' }}</div>

    <div class="message-bubble__main">
      <div class="message-bubble__meta">
        <span class="message-bubble__role">{{ isUser ? '我' : 'AI 陪伴助手' }}</span>
        <span v-if="timeText" class="message-bubble__time">{{ timeText }}</span>
      </div>

      <div class="message-bubble__body">
        <p v-for="(text, index) in paragraphs" :key="index" class="message-bubble__text">
          {{ text }}
        </p>
        <span v-if="props.streaming" class="message-bubble__cursor" />
      </div>

      <div v-if="!isUser" class="message-bubble__tags">
        <el-tag
          v-if="props.message.emotion"
          size="small"
          effect="plain"
          :color="emotionColor"
          class="message-bubble__emotion"
        >
          情绪：{{ props.message.emotion }}
        </el-tag>
        <el-tag v-if="riskMeta" size="small" effect="dark" :color="riskMeta.color">
          {{ riskMeta.label }}
        </el-tag>
      </div>

      <div
        v-if="riskMeta && props.message.riskLevel && props.message.riskLevel !== 'none'"
        class="message-bubble__risk"
      >
        检测到情绪风险信号：{{ riskMeta.label }}。如需要，可联系学校心理咨询中心或拨打心理援助热线。
      </div>

      <div class="message-bubble__actions">
        <el-button link size="small" @click="onFavorite">收藏</el-button>
        <el-button
          v-if="!isUser && props.canRegenerate"
          link
          size="small"
          :disabled="props.streaming"
          @click="onRegenerate"
        >
          重新生成
        </el-button>
        <el-button
          v-if="!isUser"
          link
          size="small"
          :loading="props.voiceLoading"
          @click="onPlay"
        >
          语音播报
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.message-bubble {
  display: flex;
  gap: var(--aec-space-sm);
  margin-bottom: var(--aec-space-md);
}

.message-bubble.is-user {
  flex-direction: row-reverse;
}

.message-bubble__avatar {
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  background: var(--aec-primary);
  border-radius: 50%;
}

.is-user .message-bubble__avatar {
  background: var(--aec-success);
}

.message-bubble__main {
  max-width: min(76%, 720px);
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-xs);
}

.message-bubble__meta {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.is-user .message-bubble__meta {
  justify-content: flex-end;
}

.message-bubble__role {
  font-weight: 600;
  color: var(--aec-text);
}

.message-bubble__body {
  padding: var(--aec-space-sm) var(--aec-space-md);
  background: var(--aec-card-bg);
  border: 1px solid var(--aec-border);
  border-radius: var(--aec-radius);
  box-shadow: var(--aec-shadow-sm);
  word-break: break-word;
}

.is-user .message-bubble__body {
  background: var(--aec-primary);
  border-color: var(--aec-primary);
  color: #fff;
}

.message-bubble__text {
  margin: 0 0 6px;
  white-space: pre-wrap;
  line-height: 1.75;
}

.message-bubble__text:last-child {
  margin-bottom: 0;
}

.message-bubble__cursor {
  display: inline-block;
  width: 6px;
  height: 14px;
  margin-left: 2px;
  vertical-align: text-bottom;
  background: var(--aec-primary);
  animation: blink 1s step-end infinite;
}

@keyframes blink {
  50% {
    opacity: 0;
  }
}

.message-bubble__tags {
  display: flex;
  flex-wrap: wrap;
  gap: var(--aec-space-xs);
}

.message-bubble__emotion {
  color: var(--aec-text);
}

.message-bubble__risk {
  padding: var(--aec-space-sm) var(--aec-space-md);
  font-size: 12px;
  line-height: 1.6;
  color: var(--aec-danger);
  background: rgba(229, 106, 106, 0.08);
  border-left: 3px solid var(--aec-danger);
  border-radius: var(--aec-radius-sm);
}

.message-bubble__actions {
  display: flex;
  gap: var(--aec-space-xs);
}

.is-user .message-bubble__actions {
  justify-content: flex-end;
}
</style>
