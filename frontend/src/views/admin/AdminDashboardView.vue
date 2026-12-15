<script setup lang="ts">
/**
 * 管理端数据看板：核心指标卡片 + 趋势占位。
 */
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { AdminDashboard } from '@/types/admin'
import { getDashboard } from '@/api/admin'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'
import EmptyState from '@/components/common/EmptyState.vue'

interface StatCard {
  key: string
  label: string
  value: number
  tip: string
  color: string
}

const dashboard = ref<AdminDashboard | null>(null)
const loading = ref(false)

/** 统计卡片 */
const statCards = computed<StatCard[]>(() => [
  {
    key: 'totalUsers',
    label: '用户总数',
    value: dashboard.value?.totalUsers ?? 0,
    tip: '含学生、咨询师与管理员',
    color: 'var(--aec-primary)'
  },
  {
    key: 'totalStudents',
    label: '学生用户',
    value: dashboard.value?.totalStudents ?? 0,
    tip: '平台主要服务对象',
    color: 'var(--aec-success)'
  },
  {
    key: 'totalCounselors',
    label: '咨询师',
    value: dashboard.value?.totalCounselors ?? 0,
    tip: '可预约的咨询师账号',
    color: 'var(--aec-warning)'
  },
  {
    key: 'totalConversations',
    label: '会话总数',
    value: dashboard.value?.totalConversations ?? 0,
    tip: '累计发起的对话会话',
    color: 'var(--aec-primary)'
  },
  {
    key: 'totalMessages',
    label: '消息总数',
    value: dashboard.value?.totalMessages ?? 0,
    tip: '用户与 AI 的往来消息',
    color: 'var(--aec-primary-light)'
  },
  {
    key: 'totalDiaries',
    label: '情绪日记',
    value: dashboard.value?.totalDiaries ?? 0,
    tip: '用户主动记录的心情',
    color: 'var(--aec-success)'
  },
  {
    key: 'totalEmotionRecords',
    label: '情绪记录',
    value: dashboard.value?.totalEmotionRecords ?? 0,
    tip: 'AI 识别出的情绪数据',
    color: 'var(--aec-info)'
  },
  {
    key: 'riskCount',
    label: '风险消息',
    value: dashboard.value?.riskCount ?? 0,
    tip: '需要优先关注的高风险内容',
    color: 'var(--aec-danger)'
  }
])

/** 加载看板数据 */
async function loadDashboard(): Promise<void> {
  loading.value = true
  try {
    dashboard.value = await getDashboard()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '看板数据加载失败')
    dashboard.value = null
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  void loadDashboard()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">运营看板</h2>
        <p class="aec-page-subtitle">平台整体使用情况与风险概览</p>
      </div>
      <el-button :loading="loading" @click="loadDashboard">刷新</el-button>
    </div>

    <LoadingSkeleton v-if="loading" :rows="5" />

    <template v-else>
      <div class="dashboard__grid">
        <div v-for="card in statCards" :key="card.key" class="aec-card dashboard__card">
          <span class="dashboard__label">{{ card.label }}</span>
          <span class="dashboard__value" :style="{ color: card.color }">{{ card.value }}</span>
          <span class="dashboard__tip">{{ card.tip }}</span>
        </div>
      </div>

      <div class="aec-card">
        <h3 class="dashboard__section-title">趋势概览</h3>
        <EmptyState description="趋势图表位：可接入每周会话量与情绪强度统计" />
      </div>
    </template>
  </div>
</template>

<style scoped>
.dashboard__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--aec-space-md);
}

.dashboard__card {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-xs);
  padding: var(--aec-space-md);
}

.dashboard__label {
  font-size: 13px;
  color: var(--aec-text-secondary);
}

.dashboard__value {
  font-size: 26px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.dashboard__tip {
  font-size: 12px;
  color: var(--aec-text-placeholder);
}

.dashboard__section-title {
  margin: 0 0 var(--aec-space-md);
  font-size: 15px;
  color: var(--aec-text);
}
</style>
