<script setup lang="ts">
/**
 * 聊天输入区：多行输入、发送 / 停止、录音入口。
 */
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import VoiceRecorder from './VoiceRecorder.vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    disabled?: boolean
    loading?: boolean
  }>(),
  {
    disabled: false,
    loading: false
  }
)

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void
  (e: 'send'): void
  (e: 'stop'): void
  (e: 'voice'): void
}>()

/** 是否展开录音面板 */
const showRecorder = ref(false)

function onInput(value: string): void {
  emit('update:modelValue', value)
}

/** 回车发送，Shift + 回车换行 */
function onKeydown(event: KeyboardEvent): void {
  if (event.key !== 'Enter' || event.shiftKey) {
    return
  }
  event.preventDefault()
  if (!props.disabled && !props.loading && props.modelValue.trim()) {
    emit('send')
  }
}

function onSend(): void {
  if (props.disabled || props.loading || !props.modelValue.trim()) {
    return
  }
  emit('send')
}

function onVoice(): void {
  emit('voice')
  showRecorder.value = !showRecorder.value
}

/** 录音完成，当前后端仅提供语音合成，录音结果先做本地提示 */
function onRecorded(blob: Blob): void {
  showRecorder.value = false
  if (blob.size > 0) {
    ElMessage.info('录音已完成，语音转写功能暂未开放')
  }
}

function onCancelRecord(): void {
  showRecorder.value = false
}
</script>

<template>
  <div class="chat-input">
    <VoiceRecorder v-if="showRecorder" :disabled="props.disabled" @recorded="onRecorded" @cancel="onCancelRecord" />

    <el-input
      :model-value="props.modelValue"
      type="textarea"
      :rows="3"
      resize="none"
      maxlength="1000"
      show-word-limit
      placeholder="说说此刻的心情吧，回车发送，Shift + 回车换行"
      :disabled="props.disabled"
      @update:model-value="onInput"
      @keydown="onKeydown"
    />

    <div class="chat-input__actions">
      <span class="chat-input__tip">AI 陪伴不替代专业诊断，如遇危机请及时求助</span>
      <div class="chat-input__buttons">
        <el-button :disabled="props.disabled" @click="onVoice">录音</el-button>
        <el-button v-if="props.loading" type="danger" plain @click="emit('stop')">
          停止生成
        </el-button>
        <el-button v-else type="primary" :disabled="props.disabled" @click="onSend">
          发送
        </el-button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.chat-input {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-md);
  background: var(--aec-card-bg);
  border-top: 1px solid var(--aec-border);
}

.chat-input__actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--aec-space-sm);
  flex-wrap: wrap;
}

.chat-input__tip {
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.chat-input__buttons {
  display: flex;
  gap: var(--aec-space-sm);
}
</style>
