<script setup lang="ts">
/**
 * 知识库引用卡片：展示检索来源与相似度。
 */
import type { RefItem } from '@/types/chat'
import { truncate } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    references: RefItem[]
  }>(),
  {
    references: () => []
  }
)

const emit = defineEmits<{
  (e: 'select', reference: RefItem): void
}>()

/** 相似度百分比 */
function scoreText(score: number): string {
  const value = Number(score) || 0
  return `${(value * 100).toFixed(0)}%`
}
</script>

<template>
  <div v-if="props.references.length" class="reference-card">
    <div class="reference-card__title">参考来源（{{ props.references.length }}）</div>
    <ul class="reference-card__list">
      <li
        v-for="(item, index) in props.references"
        :key="`${item.source}-${index}`"
        class="reference-card__item"
        @click="emit('select', item)"
      >
        <div class="reference-card__head">
          <span class="reference-card__name">{{ item.title || '未命名来源' }}</span>
          <el-tag size="small" effect="plain" type="primary">相似度 {{ scoreText(item.score) }}</el-tag>
        </div>
        <p class="reference-card__content">{{ truncate(item.content, 90) }}</p>
        <span v-if="item.source" class="reference-card__source">来源：{{ item.source }}</span>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.reference-card {
  padding: var(--aec-space-sm) var(--aec-space-md);
  margin-bottom: var(--aec-space-md);
  background: var(--aec-card-bg);
  border: 1px dashed var(--aec-border);
  border-radius: var(--aec-radius-sm);
}

.reference-card__title {
  font-size: 12px;
  font-weight: 600;
  color: var(--aec-text-secondary);
  margin-bottom: var(--aec-space-xs);
}

.reference-card__list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.reference-card__item {
  padding: var(--aec-space-sm);
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
  cursor: pointer;
  transition: background 0.2s ease;
}

.reference-card__item:hover {
  background: var(--aec-primary-soft);
}

.reference-card__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--aec-space-sm);
}

.reference-card__name {
  font-size: 13px;
  font-weight: 600;
  color: var(--aec-text);
}

.reference-card__content {
  margin: var(--aec-space-xs) 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--aec-text-secondary);
}

.reference-card__source {
  font-size: 12px;
  color: var(--aec-text-placeholder);
}
</style>
