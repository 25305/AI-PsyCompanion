<script setup lang="ts">
/**
 * 情绪标签选择：单选用作主情绪，多选可用作次要情绪 / 标签。
 */
import { computed } from 'vue'
import { EMOTION_OPTIONS } from '@/constants/emotion'

const props = withDefaults(
  defineProps<{
    modelValue: string | string[] | null
    multiple?: boolean
  }>(),
  {
    multiple: false
  }
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: string | string[] | null): void
}>()

/** 当前选中的情绪集合 */
const selected = computed<string[]>(() => {
  if (Array.isArray(props.modelValue)) {
    return props.modelValue
  }
  return props.modelValue ? [props.modelValue] : []
})

/** 点击切换选中态 */
function toggle(value: string): void {
  if (props.multiple) {
    const next = selected.value.includes(value)
      ? selected.value.filter((item) => item !== value)
      : [...selected.value, value]
    emit('update:modelValue', next)
    return
  }
  emit('update:modelValue', selected.value.includes(value) ? null : value)
}
</script>

<template>
  <div class="emotion-tag-select">
    <button
      v-for="option in EMOTION_OPTIONS"
      :key="option.value"
      type="button"
      class="emotion-tag-select__item"
      :class="{ 'is-active': selected.includes(option.value) }"
      :style="selected.includes(option.value) ? { borderColor: option.color, color: option.color } : undefined"
      @click="toggle(option.value)"
    >
      <span class="emotion-tag-select__emoji">{{ option.emoji }}</span>
      <span>{{ option.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.emotion-tag-select {
  display: flex;
  flex-wrap: wrap;
  gap: var(--aec-space-sm);
}

.emotion-tag-select__item {
  display: inline-flex;
  align-items: center;
  gap: var(--aec-space-xs);
  padding: 5px 12px;
  font-size: 13px;
  color: var(--aec-text-secondary);
  background: var(--aec-card-bg);
  border: 1px solid var(--aec-border);
  border-radius: 999px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.emotion-tag-select__item:hover {
  border-color: var(--aec-primary-light);
  color: var(--aec-primary);
}

.emotion-tag-select__item.is-active {
  background: var(--aec-primary-soft);
  font-weight: 600;
}

.emotion-tag-select__emoji {
  font-size: 14px;
}
</style>
