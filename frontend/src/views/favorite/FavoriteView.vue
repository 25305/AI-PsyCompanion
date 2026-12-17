<script setup lang="ts">
/**
 * 我的收藏：按类型筛选、查看详情、取消收藏。
 */
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { FavoriteTargetType, Resource } from '@/types/resource'
import { deleteFavorite, listFavorites } from '@/api/favorite'
import { getResource } from '@/api/resource'
import { formatDateTime, truncate } from '@/utils/format'
import PaginationBar from '@/components/common/PaginationBar.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

interface FavoriteItem {
  id: number
  targetType: string
  targetId: number
  title: string
  content?: string | null
  remark?: string | null
  createdAt?: string | null
}

/** 收藏类型选项 */
const TYPE_OPTIONS = [
  { value: 'resource', label: '心理资源' },
  { value: 'message', label: '对话消息' },
  { value: 'knowledge', label: '知识条目' }
]

const TYPE_TEXT: Record<string, string> = {
  resource: '心理资源',
  message: '对话消息',
  knowledge: '知识条目'
}

const list = ref<FavoriteItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const targetType = ref<FavoriteTargetType | ''>('')
const loading = ref(false)
const deleteVisible = ref(false)
const currentItem = ref<FavoriteItem | null>(null)

const drawerVisible = ref(false)
const detail = ref<FavoriteItem | null>(null)
const resourceDetail = ref<Resource | null>(null)
const detailLoading = ref(false)

/** 加载收藏列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      targetType: targetType.value || undefined
    }
    const result = await listFavorites(query)
    list.value = (result.list as FavoriteItem[]) || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '收藏列表加载失败')
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function onFilter(): void {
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

/** 打开详情抽屉 */
async function openDetail(item: FavoriteItem): Promise<void> {
  detail.value = item
  resourceDetail.value = null
  drawerVisible.value = true
  if (item.targetType !== 'resource') {
    return
  }
  detailLoading.value = true
  try {
    resourceDetail.value = await getResource(item.targetId)
  } catch (error) {
    ElMessage.warning(error instanceof Error ? error.message : '资源详情加载失败')
  } finally {
    detailLoading.value = false
  }
}

/** 打开取消收藏确认 */
function openDelete(item: FavoriteItem): void {
  currentItem.value = item
  deleteVisible.value = true
}

/** 确认取消收藏 */
async function confirmDelete(): Promise<void> {
  const target = currentItem.value
  if (!target) {
    return
  }
  try {
    await deleteFavorite(target.id)
    ElMessage.success('已取消收藏')
    if (list.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '取消收藏失败')
  }
}

function typeText(value: string): string {
  return TYPE_TEXT[value] || value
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
        <h2 class="aec-page-title">我的收藏</h2>
        <p class="aec-page-subtitle">收藏有用的资源与对话片段，随时回看</p>
      </div>
      <el-select v-model="targetType" placeholder="全部类型" clearable class="favorite__filter" @change="onFilter">
        <el-option v-for="item in TYPE_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
      </el-select>
    </div>

    <LoadingSkeleton v-if="loading" :rows="4" />

    <template v-else>
      <div v-if="list.length > 0" class="favorite__grid">
        <article v-for="item in list" :key="item.id" class="aec-card favorite__item">
          <div class="aec-flex-between">
            <h3 class="favorite__title">{{ item.title }}</h3>
            <el-tag size="small" effect="plain">{{ typeText(item.targetType) }}</el-tag>
          </div>
          <p class="favorite__content">{{ truncate(item.content || item.remark || '暂无内容快照', 80) }}</p>
          <div class="favorite__meta">
            <span>{{ timeText(item.createdAt) }}</span>
          </div>
          <div class="favorite__actions">
            <el-button link type="primary" size="small" @click="openDetail(item)">查看详情</el-button>
            <el-button link type="danger" size="small" @click="openDelete(item)">取消收藏</el-button>
          </div>
        </article>
      </div>

      <EmptyState v-else description="还没有收藏内容">
        <template #actions>
          <el-button type="primary" @click="$router.push('/chat')">去对话页看看</el-button>
        </template>
      </EmptyState>
    </template>

    <div v-if="total > 0" class="favorite__pager">
      <PaginationBar
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="onPageChange"
        @update:page-size="onPageSizeChange"
      />
    </div>

    <el-drawer v-model="drawerVisible" title="收藏详情" size="420px">
      <template v-if="detail">
        <h3 class="favorite__detail-title">{{ detail.title }}</h3>
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="类型">{{ typeText(detail.targetType) }}</el-descriptions-item>
          <el-descriptions-item label="对象 ID">{{ detail.targetId }}</el-descriptions-item>
          <el-descriptions-item label="收藏时间">{{ timeText(detail.createdAt) }}</el-descriptions-item>
          <el-descriptions-item v-if="detail.remark" label="备注">{{ detail.remark }}</el-descriptions-item>
        </el-descriptions>

        <div class="favorite__detail-body">
          <p v-if="detail.content" class="favorite__detail-text">{{ detail.content }}</p>
          <EmptyState v-else description="该收藏没有内容快照" />
        </div>

        <div v-if="resourceDetail" class="favorite__detail-resource">
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="分类">{{ resourceDetail.category }}</el-descriptions-item>
            <el-descriptions-item label="摘要">{{ resourceDetail.summary || '-' }}</el-descriptions-item>
            <el-descriptions-item v-if="resourceDetail.url" label="链接">
              <a :href="resourceDetail.url" target="_blank" rel="noopener noreferrer">打开资源</a>
            </el-descriptions-item>
          </el-descriptions>
        </div>
        <div v-else-if="detailLoading" class="favorite__detail-tip">资源详情加载中…</div>
      </template>
    </el-drawer>

    <ConfirmDialog
      v-model="deleteVisible"
      title="取消收藏"
      type="danger"
      content="确定要取消这条收藏吗？"
      confirm-text="取消收藏"
      @confirm="confirmDelete"
    />
  </div>
</template>

<style scoped>
.favorite__filter {
  width: 180px;
}

.favorite__grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: var(--aec-space-md);
}

.favorite__item {
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
  padding: var(--aec-space-md);
}

.favorite__title {
  margin: 0;
  font-size: 15px;
  color: var(--aec-text);
}

.favorite__content {
  margin: 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--aec-text-secondary);
}

.favorite__meta {
  font-size: 12px;
  color: var(--aec-text-placeholder);
}

.favorite__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--aec-space-xs);
}

.favorite__pager {
  display: flex;
  justify-content: flex-end;
}

.favorite__detail-title {
  margin: 0 0 var(--aec-space-md);
  font-size: 16px;
  color: var(--aec-text);
}

.favorite__detail-body {
  margin-top: var(--aec-space-md);
}

.favorite__detail-text {
  margin: 0;
  padding: var(--aec-space-md);
  font-size: 13px;
  line-height: 1.8;
  color: var(--aec-text);
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
  white-space: pre-wrap;
}

.favorite__detail-resource {
  margin-top: var(--aec-space-md);
}

.favorite__detail-tip {
  margin-top: var(--aec-space-sm);
  font-size: 12px;
  color: var(--aec-text-secondary);
}
</style>
