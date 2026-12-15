<script setup lang="ts">
/**
 * 情绪档案：按用户与时间范围查看平台情绪记录。
 */
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { EmotionArchiveItem } from '@/types/admin'
import { listEmotionArchive } from '@/api/admin'
import { EMOTION_COLOR_MAP } from '@/constants/emotion'
import { formatDateTime } from '@/utils/format'
import BaseTable from '@/components/common/BaseTable.vue'
import EmptyState from '@/components/common/EmptyState.vue'

const columns = [
  { prop: 'userId', label: '用户 ID', width: 100 },
  { label: '情绪', width: 110, slot: 'emotion' },
  { label: '强度', width: 100, slot: 'intensity' },
  { prop: 'stressSource', label: '压力来源', width: 120 },
  { prop: 'supportNeed', label: '支持需求', width: 130 },
  { prop: 'source', label: '数据来源', width: 110 },
  { label: '记录时间', width: 180, slot: 'recordedAt' }
]

const list = ref<EmotionArchiveItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)

const userIdText = ref('')
const dateRange = ref<string[]>([])

/** 解析用户 ID 过滤条件 */
function userIdValue(): number | undefined {
  const parsed = Number(userIdText.value)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : undefined
}

/** 加载情绪档案 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      userId: userIdValue(),
      startDate: dateRange.value.length === 2 ? dateRange.value[0] : undefined,
      endDate: dateRange.value.length === 2 ? dateRange.value[1] : undefined
    }
    const result = await listEmotionArchive(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '情绪档案加载失败')
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function onSearch(): void {
  page.value = 1
  void loadList()
}

function onReset(): void {
  userIdText.value = ''
  dateRange.value = []
  page.value = 1
  void loadList()
}

function onPageChange(value: number): void {
  page.value = value
  void loadList()
}

function onPageSizeChange(value: number): void {
  pageSize.value = value
  page.value = 1
  void loadList()
}

function emotionColor(value: string): string {
  return EMOTION_COLOR_MAP[value] || 'var(--aec-primary)'
}

function timeText(value: string | null | undefined): string {
  return value ? formatDateTime(value) : '-'
}

onMounted(() => {
  void loadList()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">情绪档案</h2>
        <p class="aec-page-subtitle">按用户与时间范围检索情绪识别记录</p>
      </div>
    </div>

    <div class="aec-card archive__filters">
      <el-input v-model="userIdText" placeholder="用户 ID" clearable class="archive__user" />
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        class="archive__range"
      />
      <el-button type="primary" @click="onSearch">筛选</el-button>
      <el-button @click="onReset">重置</el-button>
    </div>

    <div class="aec-card">
      <BaseTable
        v-if="loading || list.length > 0"
        :columns="columns"
        :data="list"
        :loading="loading"
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="onPageChange"
        @update:page-size="onPageSizeChange"
      >
        <template #emotion="{ row }">
          <el-tag size="small" effect="plain" :color="emotionColor(row.emotion)">{{ row.emotion }}</el-tag>
        </template>
        <template #intensity="{ row }">
          <span>{{ Math.round((Number(row.intensity) || 0) * 100) }}%</span>
        </template>
        <template #recordedAt="{ row }">
          <span>{{ timeText(row.recordedAt) }}</span>
        </template>
      </BaseTable>

      <EmptyState v-else description="暂无情绪档案数据" />
    </div>
  </div>
</template>

<style scoped>
.archive__filters {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  flex-wrap: wrap;
  padding: var(--aec-space-md);
}

.archive__emotion {
  width: 160px;
}

.archive__range {
  width: 260px;
}
</style>
