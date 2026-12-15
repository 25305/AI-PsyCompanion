<script setup lang="ts">
/**
 * 情绪分类占比图：环形图 + 图例。
 */
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { EmotionCategoryResult } from '@/types/emotion'
import { EMOTION_COLOR_MAP } from '@/constants/emotion'
import EmptyState from '@/components/common/EmptyState.vue'

type EmotionCategoryItem = EmotionCategoryResult['items'][number]

const props = withDefaults(
  defineProps<{
    data: EmotionCategoryItem[]
  }>(),
  {
    data: () => []
  }
)

const containerRef = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

/** 构造环形图配置 */
function buildOption(): echarts.EChartsOption {
  const items = props.data.map((item) => ({
    name: item.emotion,
    value: Number(item.count) || 0,
    itemStyle: { color: EMOTION_COLOR_MAP[item.emotion] || '#a9bcfd' }
  }))

  return {
    tooltip: { trigger: 'item' },
    legend: {
      bottom: 0,
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: '#7a8290' }
    },
    series: [
      {
        name: '情绪占比',
        type: 'pie',
        radius: ['44%', '68%'],
        center: ['50%', '44%'],
        avoidLabelOverlap: true,
        label: { formatter: '{b} {d}%', color: '#7a8290' },
        labelLine: { length: 10, length2: 8 },
        data: items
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
  <div class="emotion-category-chart">
    <div v-show="props.data.length > 0" ref="containerRef" class="emotion-category-chart__canvas" />
    <EmptyState v-if="props.data.length === 0" description="暂无情绪分类数据" />
  </div>
</template>

<style scoped>
.emotion-category-chart {
  width: 100%;
}

.emotion-category-chart__canvas {
  width: 100%;
  height: 320px;
}
</style>
