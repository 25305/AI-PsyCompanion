<script setup lang="ts">
/**
 * 通用表单弹窗：默认插槽放表单内容，底部统一取消 / 确定。
 */

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    width?: string | number
    loading?: boolean
    confirmText?: string
  }>(),
  {
    width: '520px',
    loading: false,
    confirmText: '确定'
  }
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'submit'): void
  (e: 'cancel'): void
}>()

/** 弹窗显隐变化 */
function onVisibleChange(value: boolean): void {
  emit('update:modelValue', value)
  if (!value) {
    emit('cancel')
  }
}

/** 取消 */
function onCancel(): void {
  emit('update:modelValue', false)
  emit('cancel')
}

/** 提交 */
function onSubmit(): void {
  emit('submit')
}
</script>

<template>
  <el-dialog
    :model-value="props.modelValue"
    :title="props.title"
    :width="props.width"
    :close-on-click-modal="false"
    align-center
    @update:model-value="onVisibleChange"
  >
    <slot />

    <template #footer>
      <div class="base-form-dialog__footer">
        <el-button :disabled="props.loading" @click="onCancel">取消</el-button>
        <el-button type="primary" :loading="props.loading" @click="onSubmit">
          {{ props.confirmText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.base-form-dialog__footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--aec-space-sm);
}
</style>
