<script setup lang="ts">
/**
 * 工具调用状态：展示 AI 正在调用的工具及结果。
 */
import { computed } from 'vue'
import type { ToolStatus } from '@/types/chat'

const props = withDefaults(
  defineProps<{
    tools: ToolStatus[]
  }>(),
  {
    tools: () => []
  }
)

/** 状态 -> 文案 */
const STATUS_TEXT: Record<string, string> = {
  running: '正在调用工具…',
  success: '工具已返回结果',
  failed: '工具调用失败'
}

/** 当前有工具在执行 */
const running = computed(() => props.tools.some((item) => item.status === 'running'))

function statusText(status: string): string {
  return STATUS_TEXT[status] || '工具状态未知'
}
</script>

<template>
  <div v-if="props.tools.length" class="tool-status">
    <div class="tool-status__head">
      <span class="tool-status__dot" :class="{ 'is-running': running }" />
      <span>{{ running ? '正在调用工具…' : '工具调用记录' }}</span>
    </div>
    <ul class="tool-status__list">
      <li v-for="(tool, index) in props.tools" :key="`${tool.name}-${index}`" class="tool-status__item">
        <span class="tool-status__name">{{ tool.name }}</span>
        <span class="tool-status__state" :class="`is-${tool.status}`">{{ statusText(tool.status) }}</span>
        <span v-if="tool.message" class="tool-status__message">{{ tool.message }}</span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.tool-status {
  padding: var(--aec-space-sm) var(--aec-space-md);
  margin-bottom: var(--aec-space-md);
  font-size: 12px;
  color: var(--aec-text-secondary);
  background: var(--aec-primary-soft);
  border-radius: var(--aec-radius-sm);
}

.tool-status__head {
  display: flex;
  align-items: center;
  gap: var(--aec-space-xs);
}

.tool-status__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--aec-success);
}

.tool-status__dot.is-running {
  background: var(--aec-primary);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0.35;
    transform: scale(0.85);
  }
  50% {
    opacity: 1;
    transform: scale(1.15);
  }
}

.tool-status__list {
  margin: var(--aec-space-xs) 0 0;
  padding-left: var(--aec-space-md);
}

.tool-status__item {
  line-height: 1.8;
}

.tool-status__name {
  color: var(--aec-text);
}

.tool-status__state {
  margin-left: var(--aec-space-xs);
}

.tool-status__state.is-running {
  color: var(--aec-primary);
}

.tool-status__state.is-success {
  color: var(--aec-success);
}

.tool-status__state.is-failed {
  color: var(--aec-danger);
}

.tool-status__message {
  margin-left: var(--aec-space-xs);
}
</style>
