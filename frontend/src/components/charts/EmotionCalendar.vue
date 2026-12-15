<script setup lang="ts">
/**
 * 情绪日历热度图：按日期展示情绪得分。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import EmptyState from '@/components/common/EmptyState.vue'

interface CalendarPoint {
  date: string
  score: number
}

const props = withDefaults(
  defineProps<{
    data: CalendarPoint[]
  }>(),
  {
    data: () => []
  }
)

const containerRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

/** 今天（YYYY-MM-DD） */
function todayText(): string {
  const now = new Date()
  const month = `${now.getMonth() + 1}`.padStart(2, '0')
  const day = `${now.getDate()}`.padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

/** 计算日期区间 */
function buildRange(): [string, string] {
  const dates = props.data
    .map((item) => item.date)
    .filter((item) => typeof item === 'string' && item.length >= 10)
    .sort()
  if (!dates.length) {
    const today = todayText()
    return [today, today]
  }
  return [dates[0], dates[dates.length - 1]]
}

/** 构造日历热度图配置 */
function buildOption(): echarts.EChartsOption {
  const range = buildRange()
  const seriesData = props.data.map((item) => [item.date, Number(item.score) || 0])

  return {
    tooltip: { trigger: 'item' },
    visualMap: {
      min: 0,
      max: 5,
      orient: 'horizontal',
      left: 'center',
      bottom: 4,
      itemWidth: 12,
      itemHeight: 80,
      textStyle: { color: '#7a8290' },
      inRange: { color: ['#eef1f8', '#a9bcfd', '#6b8afd', '#4a6be0'] }
    },
    calendar: {
      range,
      top: 36,
      left: 44,
      right: 24,
      cellSize: ['auto', 18],
      splitLine: { show: false },
      itemStyle: { color: '#f7f9fc', borderWidth: 1, borderColor: '#ffffff' },
      dayLabel: { nameMap: 'ZH', color: '#7a8290' },
      monthLabel: { nameMap: 'ZH', color: '#7a8290' },
      yearLabel: { show: true, color: '#7a8290' }
    },
    series: [
      {
        type: 'heatmap',
        coordinateSystem: 'calendar',
        data: seriesData
      }
    ]
  }
}

/** 渲染图表 */
function render(): void {
  if (!chart) {
    return
  }
  chart.setOption(buildOption(), true)
}

/** 窗口变化自适应 */
function handleResize(): void {
  chart?.resize()
}

onMounted(() => {
  if (!containerRef.value) {
    return
  }
  chart = echarts.init(containerRef.value)
  render()
  window.addEventListener('resize', handleResize)
})

watch(
  () => props.data,
  () => {
    render()
    chart?.resize()
  },
  { deep: true }
)

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
  chart = null
})
</script>

<template>
  <div class="emotion-calendar">
    <div v-show="props.data.length > 0" ref="containerRef" class="emotion-calendar__canvas" />
    <EmptyState v-if="props.data.length === 0" description="暂无日历数据" />
  </div>
</template>

<style scoped>
.emotion-calendar {
  width: 100%;
}

.emotion-calendar__canvas {
  width: 100%;
  height: 320px;
}
</style>
