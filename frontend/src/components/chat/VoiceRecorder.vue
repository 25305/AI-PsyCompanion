<script setup lang="ts">
/**
 * 录音组件：基于 MediaRecorder，不支持时给出提示。
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'

const props = withDefaults(
  defineProps<{
    disabled?: boolean
  }>(),
  {
    disabled: false
  }
)

const emit = defineEmits<{
  (e: 'recorded', blob: Blob): void
  (e: 'cancel'): void
}>()

const supported = ref(true)
const recording = ref(false)
const seconds = ref(0)
const errorText = ref('')

let recorder: MediaRecorder | null = null
let stream: MediaStream | null = null
let timer: number | null = null
let chunks: Blob[] = []

/** 释放录音资源 */
function cleanup(): void {
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
  if (stream) {
    stream.getTracks().forEach((track) => track.stop())
    stream = null
  }
  recorder = null
  recording.value = false
}

/** 开始录音 */
async function start(): Promise<void> {
  if (props.disabled || recording.value) {
    return
  }
  if (typeof MediaRecorder === 'undefined' || !navigator.mediaDevices) {
    supported.value = false
    errorText.value = '当前浏览器不支持录音，请手动输入文字'
    return
  }

  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    const mimeType = MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : ''
    recorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream)
    chunks = []
    recorder.ondataavailable = (event: BlobEvent) => {
      if (event.data.size > 0) {
        chunks.push(event.data)
      }
    }
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: mimeType || 'audio/webm' })
      cleanup()
      emit('recorded', blob)
    }
    recorder.start()
    recording.value = true
    seconds.value = 0
    timer = window.setInterval(() => {
      seconds.value += 1
    }, 1000)
  } catch {
    errorText.value = '无法访问麦克风，请检查浏览器权限设置'
    cleanup()
  }
}

/** 停止并提交录音 */
function stop(): void {
  if (recorder && recording.value) {
    recorder.stop()
  }
}

/** 取消录音 */
function cancel(): void {
  if (recorder) {
    recorder.onstop = null
    if (recording.value) {
      recorder.stop()
    }
  }
  cleanup()
  emit('cancel')
}

/** 录音时长展示 */
function durationText(): string {
  const minute = Math.floor(seconds.value / 60)
  const second = seconds.value % 60
  return `${minute.toString().padStart(2, '0')}:${second.toString().padStart(2, '0')}`
}

onMounted(() => {
  void start()
})

onBeforeUnmount(cleanup)
</script>

<template>
  <div class="voice-recorder">
    <template v-if="supported">
      <span class="voice-recorder__dot" :class="{ 'is-active': recording }" />
      <span class="voice-recorder__text">
        {{ recording ? `正在录音 ${durationText()}` : '录音已结束' }}
      </span>
    </template>
    <span v-else class="voice-recorder__error">{{ errorText }}</span>

    <div class="voice-recorder__actions">
      <el-button size="small" :disabled="!recording" @click="stop">停止并发送</el-button>
      <el-button size="small" type="text" @click="cancel">取消</el-button>
    </div>
  </div>
</template>

<style scoped>
.voice-recorder {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-sm) var(--aec-space-md);
  background: var(--aec-primary-soft);
  border-radius: var(--aec-radius-sm);
  font-size: 13px;
}

.voice-recorder__dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--aec-info);
}

.voice-recorder__dot.is-active {
  background: var(--aec-danger);
  animation: recording 1s ease-in-out infinite;
}

@keyframes recording {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.3;
  }
}

.voice-recorder__error {
  color: var(--aec-danger);
}

.voice-recorder__actions {
  margin-left: auto;
  display: flex;
  gap: var(--aec-space-sm);
}
</style>
