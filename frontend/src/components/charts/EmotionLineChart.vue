<script setup lang="ts">
/**
 * 情绪趋势折线图：面积渐变 + 窗口自适应。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { EmotionTrendResult } from '@/types/emotion'
import EmptyState from '@/components/common/EmptyState.vue'

type EmotionTrendPoint = EmotionTrendResult['points'][number]

const props = withDefaults(
  defineProps<{
    data: EmotionTrendPoint[]
    height?: string
  }>(),
  {
    height: '320px'
  }
)

const containerRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

/** 构造折线图配置 */
function buildOption(): echarts.EChartsOption {
  const dates = props.data.map((item) => item.date)
  const scores = props.data.map((item) => Number(item.score) || 0)

  return {
    grid: { top: 32, left: 48, right: 24, bottom: 40 },
    tooltip: { trigger: 'axis' },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: dates,
      axisLine: { lineStyle: { color: '#e8ebf2' } },
      axisLabel: { color: '#7a8290' }
    },
    yAxis: {
      type: 'value',
      min: 0,
      max: 5,
      name: '情绪强度',
      nameTextStyle: { color: '#7a8290' },
      axisLabel: { color: '#7a8290' },
      splitLine: { lineStyle: { color: '#f0f2f7' } }
    },
    series: [
      {
        name: '情绪强度',
        type: 'line',
        smooth: true,
        symbolSize: 7,
        data: scores,
        lineStyle: { width: 3, color: '#6b8afd' },
        itemStyle: { color: '#6b8afd' },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(107, 138, 253, 0.45)' },
            { offset: 1, color: 'rgba(107, 138, 253, 0.02)' }
          ])
        }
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
  <div class="emotion-line-chart">
    <div v-show="props.data.length > 0" ref="containerRef" class="emotion-line-chart__canvas" :style="{ height: props.height }" />
    <EmptyState v-if="props.data.length === 0" description="暂无情绪趋势数据，先去记录一条心情吧" />
  </div>
</template>

<style scoped>
.emotion-line-chart {
  width: 100%;
}

.emotion-line-chart__canvas {
  width: 100%;
  height: 320px;
}
</style>
