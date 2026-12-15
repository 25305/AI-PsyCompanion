<script setup lang="ts">
/**
 * 情绪练习页：呼吸练习 + 计时 + 练习前后感受记录（本地存储）。
 */
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { clearExerciseRecords, listExerciseRecords, saveExerciseRecord } from '@/api/exercise'
import { formatDateTime } from '@/utils/format'
import BreathingAnimation from '@/components/exercise/BreathingAnimation.vue'
import ExerciseTimer from '@/components/exercise/ExerciseTimer.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'

type Phase = 'inhale' | 'hold' | 'exhale' | 'rest'

interface ExerciseItem {
  key: string
  name: string
  desc: string
  duration: number
  /** cycle 按 4-7-8 节奏切换阶段，rest 只做放松 */
  mode: 'cycle' | 'rest'
  steps: string
}

interface ExerciseRecordItem {
  id: string
  name: string
  duration: number
  scoreBefore: number
  scoreAfter: number
  createdAt: string
}

const EXERCISES: ExerciseItem[] = [
  {
    key: 'breath-478',
    name: '4-7-8 呼吸',
    desc: '吸气 4 秒、屏息 7 秒、呼气 8 秒，快速降低生理唤醒',
    duration: 60,
    mode: 'cycle',
    steps: '找一个舒服的坐姿，舌尖轻抵上颚，跟随圆圈的节奏呼吸'
  },
  {
    key: 'relax-478',
    name: '478 放松',
    desc: '延长练习时长，让身体逐步进入放松状态',
    duration: 120,
    mode: 'cycle',
    steps: '闭上双眼，把注意力放在呼吸和肩膀的放松上'
  },
  {
    key: 'mindful-3min',
    name: '正念 3 分钟',
    desc: '不评判地觉察呼吸、身体感受与念头',
    duration: 180,
    mode: 'rest',
    steps: '保持自然呼吸，注意力回到当下，走神时温柔地带回来'
  }
]

const CYCLE: { phase: Phase; seconds: number }[] = [
  { phase: 'inhale', seconds: 4 },
  { phase: 'hold', seconds: 7 },
  { phase: 'exhale', seconds: 8 }
]

const currentKey = ref<string>(EXERCISES[0].key)
const running = ref(false)
const elapsed = ref(0)
const phase = ref<Phase>('rest')
const finished = ref(false)
const scoreBefore = ref(50)
const scoreAfter = ref(50)
const records = ref<ExerciseRecordItem[]>([])
const saving = ref(false)
const clearVisible = ref(false)

/** 当前练习 */
const current = computed<ExerciseItem>(
  () => EXERCISES.find((item) => item.key === currentKey.value) || EXERCISES[0]
)

/** 是否进行中 */
const inProgress = computed(() => running.value || elapsed.value > 0)

/** 根据时长计算当前阶段 */
function computePhase(seconds: number): Phase {
  if (current.value.mode === 'rest') {
    return 'rest'
  }
  const cycleSeconds = CYCLE.reduce((total, item) => total + item.seconds, 0)
  const position = seconds % cycleSeconds
  let boundary = 0
  for (const item of CYCLE) {
    boundary += item.seconds
    if (position < boundary) {
      return item.phase
    }
  }
  return 'exhale'
}

/** 切换练习 */
function onSelect(item: ExerciseItem): void {
  if (inProgress.value) {
    ElMessage.warning('请先结束当前练习')
    return
  }
  currentKey.value = item.key
  elapsed.value = 0
  phase.value = 'rest'
  finished.value = false
}

/** 开始 / 继续 */
function onStart(): void {
  if (elapsed.value >= current.value.duration) {
    elapsed.value = 0
    finished.value = false
  }
  running.value = true
}

/** 暂停 */
function onPause(): void {
  running.value = false
}

/** 结束练习 */
function onStop(): void {
  running.value = false
  finished.value = true
}

/** 计时器每秒回调 */
function onTick(value: number): void {
  elapsed.value = value
  phase.value = computePhase(value)
}

/** 计时器完成 */
function onFinish(): void {
  running.value = false
  finished.value = true
  ElMessage.success('练习完成，记录一下此刻的感受吧')
}

function onRunningChange(value: boolean): void {
  running.value = value
}

/** 保存练习记录 */
async function onSave(): Promise<void> {
  saving.value = true
  try {
    await saveExerciseRecord({
      id: `${current.value.key}-${Date.now()}`,
      type: current.value.key,
      name: current.value.name,
      duration: current.value.duration,
      elapsed: elapsed.value,
      scoreBefore: scoreBefore.value,
      scoreAfter: scoreAfter.value,
      createdAt: new Date().toISOString()
    })
    ElMessage.success('练习记录已保存')
    finished.value = false
    elapsed.value = 0
    phase.value = 'rest'
    await loadRecords()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存练习记录失败')
  } finally {
    saving.value = false
  }
}

/** 加载练习记录 */
async function loadRecords(): Promise<void> {
  try {
    const result = await listExerciseRecords()
    records.value = (result as ExerciseRecordItem[]) || []
  } catch {
    records.value = []
  }
}

/** 清空记录 */
async function confirmClear(): Promise<void> {
  try {
    await clearExerciseRecords()
    records.value = []
    ElMessage.success('练习记录已清空')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '清空失败')
  }
}

function timeText(value: string): string {
  return value ? formatDateTime(value) : '-'
}

onMounted(() => {
  void loadRecords()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">情绪练习</h2>
        <p class="aec-page-subtitle">用几分钟的呼吸练习，让紧绷的身体先松下来</p>
      </div>
      <el-button :disabled="records.length === 0" @click="clearVisible = true">清空记录</el-button>
    </div>

    <div class="exercise-layout">
      <div class="exercise-layout__list">
        <button
          v-for="item in EXERCISES"
          :key="item.key"
          type="button"
          class="aec-card exercise-layout__item"
          :class="{ 'is-active': item.key === currentKey }"
          @click="onSelect(item)"
        >
          <div class="aec-flex-between">
            <span class="exercise-layout__name">{{ item.name }}</span>
            <span class="exercise-layout__duration">{{ Math.round(item.duration / 60) }} 分钟</span>
          </div>
          <p class="exercise-layout__desc">{{ item.desc }}</p>
        </button>
      </div>

      <div class="aec-card exercise-layout__panel">
        <div class="exercise-layout__stage">
          <BreathingAnimation :running="running" :phase="phase" />
          <ExerciseTimer
            :duration="current.duration"
            :running="running"
            @tick="onTick"
            @finish="onFinish"
            @update:running="onRunningChange"
          />
        </div>

        <p class="exercise-layout__steps">{{ current.steps }}</p>

        <div class="exercise-layout__actions">
          <el-button type="primary" :disabled="running" @click="onStart">
            {{ elapsed > 0 ? '继续练习' : '开始练习' }}
          </el-button>
          <el-button :disabled="!running" @click="onPause">暂停</el-button>
          <el-button :disabled="!inProgress" @click="onStop">结束练习</el-button>
        </div>

        <div v-if="finished" class="exercise-layout__feedback">
          <h3 class="exercise-layout__feedback-title">练习前后感受对比</h3>
          <div class="exercise-layout__slider">
            <span class="exercise-layout__slider-label">练习前紧张程度：{{ scoreBefore }}%</span>
            <el-slider v-model="scoreBefore" :min="0" :max="100" :step="5" />
          </div>
          <div class="exercise-layout__slider">
            <span class="exercise-layout__slider-label">练习后紧张程度：{{ scoreAfter }}%</span>
            <el-slider v-model="scoreAfter" :min="0" :max="100" :step="5" />
          </div>
          <el-button type="primary" :loading="saving" @click="onSave">保存练习记录</el-button>
        </div>
      </div>
    </div>

    <div class="aec-card">
      <h3 class="exercise-records__title">练习记录</h3>
      <ul v-if="records.length > 0" class="exercise-records">
        <li v-for="item in records" :key="item.id" class="exercise-records__item">
          <span class="exercise-records__name">{{ item.name }}</span>
          <span class="exercise-records__meta">紧张程度 {{ item.scoreBefore }}% → {{ item.scoreAfter }}%</span>
          <span class="exercise-records__time">{{ timeText(item.createdAt) }}</span>
        </li>
      </ul>
      <EmptyState v-else description="还没有练习记录，完成一次练习后会自动保存在本地" />
    </div>

    <ConfirmDialog
      v-model="clearVisible"
      title="清空练习记录"
      type="danger"
      content="将清空本地保存的全部练习记录，确定继续吗？"
      confirm-text="清空"
      @confirm="confirmClear"
    />
  </div>
</template>

<style scoped>
.exercise-layout {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: var(--aec-space-md);
  align-items: start;
}

.exercise-layout__list {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.exercise-layout__item {
  text-align: left;
  cursor: pointer;
  border: 1px solid var(--aec-border);
  background: var(--aec-card-bg);
  transition: all 0.2s ease;
}

.exercise-layout__item:hover {
  border-color: var(--aec-primary-light);
}

.exercise-layout__item.is-active {
  border-color: var(--aec-primary);
  background: var(--aec-primary-soft);
}

.exercise-layout__name {
  font-size: 14px;
  font-weight: 600;
  color: var(--aec-text);
}

.exercise-layout__duration {
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.exercise-layout__desc {
  margin: var(--aec-space-xs) 0 0;
  font-size: 12px;
  line-height: 1.6;
  color: var(--aec-text-secondary);
}

.exercise-layout__panel {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-md);
}

.exercise-layout__stage {
  display: flex;
  align-items: center;
  justify-content: space-around;
  gap: var(--aec-space-lg);
  flex-wrap: wrap;
}

.exercise-layout__steps {
  margin: 0;
  padding: var(--aec-space-sm) var(--aec-space-md);
  font-size: 13px;
  color: var(--aec-text-secondary);
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
}

.exercise-layout__actions {
  display: flex;
  gap: var(--aec-space-sm);
}

.exercise-layout__feedback {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-md);
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
}

.exercise-layout__feedback-title {
  margin: 0;
  font-size: 14px;
  color: var(--aec-text);
}

.exercise-layout__slider-label {
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.exercise-records__title {
  margin: 0 0 var(--aec-space-md);
  font-size: 15px;
  color: var(--aec-text);
}

.exercise-records {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.exercise-records__item {
  display: flex;
  align-items: center;
  gap: var(--aec-space-md);
  padding: var(--aec-space-sm) var(--aec-space-md);
  font-size: 13px;
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
}

.exercise-records__name {
  font-weight: 600;
  color: var(--aec-text);
}

.exercise-records__meta {
  color: var(--aec-text-secondary);
}

.exercise-records__time {
  margin-left: auto;
  font-size: 12px;
  color: var(--aec-text-placeholder);
}

@media (max-width: 900px) {
  .exercise-layout {
    grid-template-columns: 1fr;
  }
}
</style>
