<script setup lang="ts">
/**
 * 情绪日记表单：新建与编辑共用。
 */
import { computed } from 'vue'
import type { DiaryCreatePayload } from '@/types/diary'
import {
  INTENSITY_LEVELS,
  STRESS_SOURCE_OPTIONS,
  SUPPORT_NEED_OPTIONS
} from '@/constants/emotion'
import EmotionTagSelect from './EmotionTagSelect.vue'

const props = withDefaults(
  defineProps<{
    modelValue: DiaryCreatePayload
    loading?: boolean
  }>(),
  {
    loading: false
  }
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: DiaryCreatePayload): void
  (e: 'submit'): void
}>()

/** 局部更新表单字段 */
function patch(data: Partial<DiaryCreatePayload>): void {
  emit('update:modelValue', { ...props.modelValue, ...data })
}

/** 强度文案 */
const intensityText = computed(() => {
  const value = Number(props.modelValue.intensity) || 0
  const level = [...INTENSITY_LEVELS].reverse().find((item) => value >= item.value)
  return level ? `${level.label}（${(value * 100).toFixed(0)}%）` : `${(value * 100).toFixed(0)}%`
})

function onTitle(value: string): void {
  patch({ title: value })
}

function onContent(value: string): void {
  patch({ content: value })
}

function onEmotion(value: string | string[] | null): void {
  patch({ emotionPrimary: typeof value === 'string' ? value : undefined })
}

function onIntensity(value: number | number[]): void {
  if (typeof value === 'number') {
    patch({ intensity: value })
  }
}

function onStressSource(value: string): void {
  patch({ stressSource: value })
}

function onSupportNeed(value: string): void {
  patch({ supportNeed: value })
}

function onTriggerEvent(value: string): void {
  patch({ triggerEvent: value })
}

function onTags(value: string): void {
  patch({ tags: value })
}

function onDiaryDate(value: string): void {
  patch({ diaryDate: value })
}

/** 提交表单 */
function onSubmit(): void {
  emit('submit')
}
</script>

<template>
  <el-form label-width="88px" label-position="right" class="diary-form">
    <el-form-item label="标题" required>
      <el-input
        :model-value="props.modelValue.title"
        maxlength="128"
        show-word-limit
        placeholder="给今天的心情起个标题"
        @update:model-value="onTitle"
      />
    </el-form-item>

    <el-form-item label="日期" required>
      <el-date-picker
        :model-value="props.modelValue.diaryDate"
        type="date"
        value-format="YYYY-MM-DD"
        placeholder="选择日记所属日期"
        @update:model-value="onDiaryDate"
      />
    </el-form-item>

    <el-form-item label="主要情绪">
      <EmotionTagSelect :model-value="props.modelValue.emotionPrimary || null" @update:model-value="onEmotion" />
      <div class="diary-form__tip">不选择时由后端根据日记内容自动识别</div>
    </el-form-item>

    <el-form-item label="情绪强度">
      <div class="diary-form__slider">
        <el-slider
          :model-value="Number(props.modelValue.intensity) || 0"
          :min="0"
          :max="1"
          :step="0.01"
          @update:model-value="onIntensity"
        />
        <span class="diary-form__value">{{ intensityText }}</span>
      </div>
    </el-form-item>

    <el-form-item label="压力来源">
      <el-select
        :model-value="props.modelValue.stressSource || ''"
        placeholder="选择压力来源"
        clearable
        @update:model-value="onStressSource"
      >
        <el-option v-for="item in STRESS_SOURCE_OPTIONS" :key="item" :label="item" :value="item" />
      </el-select>
    </el-form-item>

    <el-form-item label="支持需求">
      <el-select
        :model-value="props.modelValue.supportNeed || ''"
        placeholder="希望获得的支持"
        clearable
        @update:model-value="onSupportNeed"
      >
        <el-option v-for="item in SUPPORT_NEED_OPTIONS" :key="item" :label="item" :value="item" />
      </el-select>
    </el-form-item>

    <el-form-item label="触发事件">
      <el-input
        :model-value="props.modelValue.triggerEvent || ''"
        maxlength="255"
        placeholder="今天发生了什么"
        @update:model-value="onTriggerEvent"
      />
    </el-form-item>

    <el-form-item label="标签">
      <el-input
        :model-value="props.modelValue.tags || ''"
        maxlength="255"
        placeholder="多个标签用英文逗号分隔，如：考试,室友"
        @update:model-value="onTags"
      />
    </el-form-item>

    <el-form-item label="内容" required>
      <el-input
        :model-value="props.modelValue.content"
        type="textarea"
        :rows="8"
        maxlength="2000"
        show-word-limit
        placeholder="记录此刻的感受、想法与身体反应…"
        @update:model-value="onContent"
      />
    </el-form-item>

    <el-form-item>
      <el-button type="primary" :loading="props.loading" @click="onSubmit">保存日记</el-button>
      <slot name="actions" />
    </el-form-item>
  </el-form>
</template>

<style scoped>
.diary-form {
  max-width: 760px;
}

.diary-form__tip {
  margin-left: var(--aec-space-sm);
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.diary-form__slider {
  display: flex;
  align-items: center;
  gap: var(--aec-space-md);
  width: 100%;
}

.diary-form__value {
  min-width: 96px;
  font-size: 13px;
  color: var(--aec-text-secondary);
}
</style>
