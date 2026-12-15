<script setup lang="ts">
/**
 * 二次确认弹窗：删除 / 停止等危险操作前确认。
 */

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    content?: string
    type?: 'warning' | 'danger' | 'info'
    confirmText?: string
  }>(),
  {
    content: '',
    type: 'warning',
    confirmText: '确定'
  }
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'confirm'): void
  (e: 'cancel'): void
}>()

/** 关闭弹窗 */
function close(): void {
  emit('update:modelValue', false)
}

/** 取消 */
function onCancel(): void {
  close()
  emit('cancel')
}

/** 确认 */
function onConfirm(): void {
  close()
  emit('confirm')
}
</script>

<template>
  <el-dialog
    :model-value="props.modelValue"
    :title="props.title"
    width="420px"
    align-center
    @update:model-value="close"
  >
    <div class="confirm-dialog__body">
      <span class="confirm-dialog__icon" :class="`is-${props.type}`">!</span>
      <span class="confirm-dialog__text">{{ props.content }}</span>
    </div>

    <template #footer>
      <div class="confirm-dialog__footer">
        <el-button @click="onCancel">取消</el-button>
        <el-button
          :type="props.type === 'danger' ? 'danger' : 'primary'"
          @click="onConfirm"
        >
          {{ props.confirmText }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.confirm-dialog__body {
  display: flex;
  align-items: flex-start;
  gap: var(--aec-space-sm);
  line-height: 1.7;
}

.confirm-dialog__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  margin-top: 2px;
  font-size: 13px;
  font-weight: 700;
  color: #fff;
  background: var(--aec-warning);
  border-radius: 50%;
  flex-shrink: 0;
}

.confirm-dialog__icon.is-danger {
  background: var(--aec-danger);
}

.confirm-dialog__icon.is-info {
  background: var(--aec-info);
}

.confirm-dialog__text {
  color: var(--aec-text);
}

.confirm-dialog__footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--aec-space-sm);
}
</style>
