<script setup lang="ts">
/**
 * 情绪日记列表：按情绪与日期筛选，支持新建、编辑、删除。
 */
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { Diary, DiaryQueryParams } from '@/types/diary'
import { listDiaries, deleteDiary } from '@/api/diary'
import { EMOTION_COLOR_MAP, EMOTION_OPTIONS } from '@/constants/emotion'
import { formatDate, truncate } from '@/utils/format'
import PaginationBar from '@/components/common/PaginationBar.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

const router = useRouter()

const list = ref<Diary[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const emotion = ref('')
const dateRange = ref<string[]>([])
const loading = ref(false)
const deleteVisible = ref(false)
const currentDiary = ref<Diary | null>(null)

/** 加载日记列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query: DiaryQueryParams = {
      page: page.value,
      pageSize: pageSize.value,
      emotion: emotion.value || undefined,
      startDate: dateRange.value.length === 2 ? dateRange.value[0] : undefined,
      endDate: dateRange.value.length === 2 ? dateRange.value[1] : undefined
    }
    const result = await listDiaries(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '日记加载失败')
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/** 筛选 */
function onSearch(): void {
  page.value = 1
  void loadList()
}

/** 重置筛选 */
function onReset(): void {
  emotion.value = ''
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

/** 新建日记 */
function onCreate(): void {
  void router.push('/diary/create')
}

/** 编辑日记 */
function onEdit(row: Diary): void {
  void router.push(`/diary/${row.id}/edit`)
}

/** 打开删除确认 */
function openDelete(row: Diary): void {
  currentDiary.value = row
  deleteVisible.value = true
}

/** 确认删除 */
async function confirmDelete(): Promise<void> {
  const target = currentDiary.value
  if (!target) {
    return
  }
  try {
    await deleteDiary(target.id)
    ElMessage.success('日记已删除')
    if (list.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

function emotionColor(value: string): string {
  return EMOTION_COLOR_MAP[value] || 'var(--aec-primary)'
}

function dayText(value: string | null | undefined): string {
  return value ? formatDate(value) : ''
}

onMounted(() => {
  void loadList()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">情绪日记</h2>
        <p class="aec-page-subtitle">记录当下的感受，让情绪有迹可循</p>
      </div>
      <el-button type="primary" @click="onCreate">写日记</el-button>
    </div>

    <div class="aec-card diary-list__filters">
      <el-select v-model="emotion" placeholder="全部情绪" clearable class="diary-list__field">
        <el-option
          v-for="item in EMOTION_OPTIONS"
          :key="item.value"
          :label="`${item.emoji} ${item.label}`"
          :value="item.value"
        />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        value-format="YYYY-MM-DD"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        class="diary-list__range"
      />
      <el-button type="primary" @click="onSearch">筛选</el-button>
      <el-button @click="onReset">重置</el-button>
    </div>

    <LoadingSkeleton v-if="loading" :rows="5" />

    <template v-else>
      <div v-if="list.length > 0" class="diary-list__grid">
        <article v-for="item in list" :key="item.id" class="aec-card diary-list__item">
          <div class="aec-flex-between">
            <h3 class="diary-list__title">{{ item.title }}</h3>
            <el-tag size="small" effect="plain" :color="emotionColor(item.emotionPrimary)">
              {{ item.emotionPrimary || '未识别' }}
            </el-tag>
          </div>

          <p class="diary-list__content">{{ truncate(item.content, 72) }}</p>

          <div class="diary-list__meta">
            <span>强度 {{ Math.round((Number(item.intensity) || 0) * 100) }}%</span>
            <span v-if="item.stressSource">来源：{{ item.stressSource }}</span>
            <span>{{ dayText(item.diaryDate || item.createdAt) }}</span>
          </div>

          <div class="diary-list__actions">
            <el-button link type="primary" size="small" @click="onEdit(item)">编辑</el-button>
            <el-button link type="danger" size="small" @click="openDelete(item)">删除</el-button>
          </div>
        </article>
      </div>

      <EmptyState v-else description="还没有日记，写下今天的心情吧">
        <template #actions>
          <el-button type="primary" @click="onCreate">写第一篇日记</el-button>
        </template>
      </EmptyState>
    </template>

    <div v-if="total > 0" class="diary-list__pager">
      <PaginationBar
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="onPageChange"
        @update:page-size="onPageSizeChange"
      />
    </div>

    <ConfirmDialog
      v-model="deleteVisible"
      title="删除日记"
      type="danger"
      content="删除后无法恢复，确定要删除这篇日记吗？"
      confirm-text="删除"
      @confirm="confirmDelete"
    />
  </div>
</template>

<style scoped>
.diary-list__filters {
  display: flex;
  align-items: center;
  gap: var(--aec-space-sm);
  flex-wrap: wrap;
  padding: var(--aec-space-md);
}

.diary-list__field {
  width: 160px;
}

.diary-list__range {
  width: 260px;
}

.diary-list__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--aec-space-md);
}

.diary-list__item {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-md);
}

.diary-list__title {
  margin: 0;
  font-size: 15px;
  color: var(--aec-text);
}

.diary-list__content {
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--aec-text-secondary);
}

.diary-list__meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--aec-space-sm);
  font-size: 12px;
  color: var(--aec-text-placeholder);
}

.diary-list__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--aec-space-xs);
}

.diary-list__pager {
  display: flex;
  justify-content: flex-end;
}
</style>
