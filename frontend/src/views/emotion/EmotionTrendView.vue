<script setup lang="ts">
/**
 * 情绪趋势页：时间范围切换 + 趋势折线 + 分类占比 + 记录摘要。
 */
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type {
  EmotionCategoryResult,
  EmotionRecord,
  EmotionTrendResult
} from '@/types/emotion'
import { getEmotionCategory, getEmotionTrend, listEmotionRecords } from '@/api/emotion'
import { EMOTION_COLOR_MAP } from '@/constants/emotion'
import { formatDateTime } from '@/utils/format'
import EmotionLineChart from '@/components/charts/EmotionLineChart.vue'
import EmotionCategoryChart from '@/components/charts/EmotionCategoryChart.vue'
import EmotionCalendar from '@/components/charts/EmotionCalendar.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'
import EmptyState from '@/components/common/EmptyState.vue'

type EmotionTrendPoint = EmotionTrendResult['points'][number]
type EmotionCategoryItem = EmotionCategoryResult['items'][number]

const range = ref<'week' | 'month'>('week')
const trendLoading = ref(false)
const categoryLoading = ref(false)
const recordsLoading = ref(false)

const trend = ref<EmotionTrendResult | null>(null)
const category = ref<EmotionCategoryResult | null>(null)
const records = ref<EmotionRecord[]>([])
/** 打卡日历固定展示近 30 天，不受周/月切换影响 */
const calendarPoints = ref<EmotionTrendPoint[]>([])
const calendarLoading = ref(false)

/** 趋势数据点 */
const points = computed<EmotionTrendPoint[]>(() => trend.value?.points || [])
/** 分类数据 */
const categoryItems = computed<EmotionCategoryItem[]>(() => category.value?.items || [])

/** 本周平均强度（满分 5） */
const averageScore = computed(() => {
  const valid = points.value.filter((item) => Number(item.count) > 0)
  if (!valid.length) {
    return '0.0'
  }
  const sum = valid.reduce((total, item) => total + (Number(item.score) || 0), 0)
  return (sum / valid.length).toFixed(1)
})

/** 记录总条数 */
const recordCount = computed(() => points.value.reduce((total, item) => total + (Number(item.count) || 0), 0))

/** 加载趋势 */
async function loadTrend(): Promise<void> {
  trendLoading.value = true
  try {
    trend.value = await getEmotionTrend(range.value)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '情绪趋势加载失败')
    trend.value = null
  } finally {
    trendLoading.value = false
  }
}

/** 加载分类占比 */
async function loadCategory(): Promise<void> {
  categoryLoading.value = true
  try {
    category.value = await getEmotionCategory()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '情绪分类加载失败')
    category.value = null
  } finally {
    categoryLoading.value = false
  }
}

/** 加载最近记录 */
async function loadRecords(): Promise<void> {
  recordsLoading.value = true
  try {
    const result = await listEmotionRecords({ page: 1, pageSize: 5 })
    records.value = result.list || []
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '情绪记录加载失败')
    records.value = []
  } finally {
    recordsLoading.value = false
  }
}

/** 加载打卡日历（近 30 天逐日强度） */
async function loadCalendar(): Promise<void> {
  calendarLoading.value = true
  try {
    const result = await getEmotionTrend('month')
    calendarPoints.value = result.points || []
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '打卡日历加载失败')
    calendarPoints.value = []
  } finally {
    calendarLoading.value = false
  }
}

/** 切换时间范围 */
function onRangeChange(value: string | number | boolean | undefined): void {
  if (value === 'week' || value === 'month') {
    range.value = value
    void loadTrend()
  }
}

function emotionColor(value: string | null | undefined): string {
  return value ? EMOTION_COLOR_MAP[value] || 'var(--aec-primary)' : 'var(--aec-primary)'
}

function timeText(value: string | null | undefined): string {
  return value ? formatDateTime(value) : '-'
}

onMounted(() => {
  void loadTrend()
  void loadCategory()
  void loadRecords()
  void loadCalendar()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">情绪趋势</h2>
        <p class="aec-page-subtitle">看见情绪起伏的规律，比纠正情绪更重要</p>
      </div>
      <el-radio-group :model-value="range" @update:model-value="onRangeChange">
        <el-radio-button value="week">近 7 天</el-radio-button>
        <el-radio-button value="month">近 30 天</el-radio-button>
      </el-radio-group>
    </div>

    <div class="trend-overview">
      <div class="aec-card trend-overview__item">
        <span class="trend-overview__label">平均情绪强度</span>
        <span class="trend-overview__value">{{ averageScore }} / 5</span>
      </div>
      <div class="aec-card trend-overview__item">
        <span class="trend-overview__label">区间记录数</span>
        <span class="trend-overview__value">{{ recordCount }} 条</span>
      </div>
      <div class="aec-card trend-overview__item">
        <span class="trend-overview__label">已识别情绪种类</span>
        <span class="trend-overview__value">{{ categoryItems.length }} 种</span>
      </div>
    </div>

    <div class="trend-grid">
      <div class="aec-card">
        <h3 class="trend-card__title">情绪强度趋势</h3>
        <LoadingSkeleton v-if="trendLoading" :rows="4" />
        <EmotionLineChart v-else :data="points" />
      </div>

      <div class="aec-card">
        <h3 class="trend-card__title">情绪分类占比</h3>
        <LoadingSkeleton v-if="categoryLoading" :rows="4" />
        <EmotionCategoryChart v-else :data="categoryItems" />
      </div>
    </div>

    <div class="aec-card trend-calendar">
      <h3 class="trend-card__title">情绪打卡日历（近 30 天）</h3>
      <LoadingSkeleton v-if="calendarLoading" :rows="4" />
      <EmotionCalendar v-else :data="calendarPoints" />
    </div>

    <div class="aec-card">
      <h3 class="trend-card__title">最近情绪记录</h3>

      <LoadingSkeleton v-if="recordsLoading" :rows="3" />
      <template v-else>
        <ul v-if="records.length > 0" class="trend-records">
          <li v-for="item in records" :key="item.id" class="trend-records__item">
            <el-tag size="small" effect="plain" :color="emotionColor(item.emotion)">
              {{ item.emotion }}
            </el-tag>
            <span class="trend-records__intensity">
              强度 {{ Math.round((Number(item.intensity) || 0) * 100) }}%
            </span>
            <span v-if="item.stressSource" class="trend-records__source">
              来源：{{ item.stressSource }}
            </span>
            <span class="trend-records__time">{{ timeText(item.recordedAt || item.createdAt) }}</span>
          </li>
        </ul>
        <EmptyState v-else description="暂无情绪记录，去对话或写日记吧" />
      </template>
    </div>
  </div>
</template>

<style scoped>
.trend-overview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: var(--aec-space-md);
}

.trend-overview__item {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-xs);
}

.trend-overview__label {
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.trend-overview__value {
  font-size: 20px;
  font-weight: 600;
  color: var(--aec-text);
}

.trend-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
  gap: var(--aec-space-md);
}

.trend-card__title {
  margin: 0 0 var(--aec-space-md);
  font-size: 15px;
  color: var(--aec-text);
}

.trend-records {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.trend-records__item {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-sm) var(--aec-space-md);
  font-size: 13px;
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
}

.trend-records__intensity,
.trend-records__source {
  color: var(--aec-text-secondary);
}

.trend-records__time {
  margin-left: auto;
  font-size: 12px;
  color: var(--aec-text-placeholder);
}
</style>
