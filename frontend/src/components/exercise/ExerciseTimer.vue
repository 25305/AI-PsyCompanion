<script setup lang="ts">
/**
 * 练习计时器：显示 mm:ss 与环形进度，按秒抛出 tick 事件。
 */
import { computed, onBeforeUnmount, ref, watch } from 'vue'

const props = withDefaults(
  defineProps<{
    duration: number
    running: boolean
  }>(),
  {
    duration: 60
  }
)

const emit = defineEmits<{
  (e: 'tick', elapsed: number): void
  (e: 'finish'): void
  (e: 'update:running', value: boolean): void
}>()

const elapsed = ref(0)
let timer: number | null = null

/** 已用时间展示 mm:ss */
const timeText = computed(() => {
  const remain = Math.max(props.duration - elapsed.value, 0)
  const minute = Math.floor(remain / 60)
  const second = remain % 60
  return `${minute.toString().padStart(2, '0')}:${second.toString().padStart(2, '0')}`
})

/** 进度百分比 */
const percent = computed(() => {
  if (props.duration <= 0) {
    return 0
  }
  return Math.min(100, Math.round((elapsed.value / props.duration) * 100))
})

/** 启动计时 */
function start(): void {
  if (timer !== null) {
    return
  }
  if (elapsed.value >= props.duration) {
    elapsed.value = 0
  }
  timer = window.setInterval(() => {
    elapsed.value += 1
    emit('tick', elapsed.value)
    if (elapsed.value >= props.duration) {
      stopTimer()
      emit('finish')
      emit('update:running', false)
    }
  }, 1000)
}

/** 停止计时 */
function stopTimer(): void {
  if (timer !== null) {
    window.clearInterval(timer)
    timer = null
  }
}

/** 重置计时 */
function reset(): void {
  stopTimer()
  elapsed.value = 0
  emit('tick', 0)
}

watch(
  () => props.running,
  (value) => {
    if (value) {
      start()
    } else {
      stopTimer()
    }
  },
  { immediate: true }
)

watch(
  () => props.duration,
  () => {
    reset()
  }
)

onBeforeUnmount(stopTimer)
</script>

<template>
  <div class="exercise-timer">
    <el-progress
      type="circle"
      :percentage="percent"
      :width="140"
      :stroke-width="10"
      color="#6b8afd"
    >
      <template #default>
        <div class="exercise-timer__content">
          <span class="exercise-timer__time">{{ timeText }}</span>
          <span class="exercise-timer__label">{{ props.running ? '进行中' : '已暂停' }}</span>
        </div>
      </template>
    </el-progress>
  </div>
</template>

<style scoped>
.exercise-timer {
  display: flex;
  justify-content: center;
}

.exercise-timer__content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.exercise-timer__time {
  font-size: 22px;
  font-weight: 600;
  color: var(--aec-text);
  font-variant-numeric: tabular-nums;
}

.exercise-timer__label {
  font-size: 12px;
  color: var(--aec-text-secondary);
}
</style>
