<script setup lang="ts">
/**
 * 学生管理：列表、搜索、启用 / 禁用账号。
 */
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { UserInfo } from '@/types/auth'
import { listStudents, updateStudentStatus } from '@/api/admin'
import { formatDateTime } from '@/utils/format'
import BaseTable from '@/components/common/BaseTable.vue'
import EmptyState from '@/components/common/EmptyState.vue'

const columns = [
  { prop: 'username', label: '账号', width: 160 },
  { prop: 'nickname', label: '昵称', width: 160 },
  { label: '最近登录', width: 180, slot: 'lastLoginAt' },
  { label: '注册时间', width: 180, slot: 'createdAt' },
  { label: '状态', width: 140, slot: 'status' }
]

const list = ref<UserInfo[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const loading = ref(false)

/** 加载学生列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      keyword: keyword.value.trim() || undefined
    }
    const result = await listStudents(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '学生列表加载失败')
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

function onPageChange(value: number): void {
  page.value = value
  void loadList()
}

function onPageSizeChange(value: number): void {
  pageSize.value = value
  page.value = 1
  void loadList()
}

/** 切换账号状态 */
async function onToggleStatus(row: UserInfo, value: boolean | string | number): Promise<void> {
  const nextStatus = value ? 1 : 0
  try {
    await updateStudentStatus(row.id, nextStatus)
    row.status = nextStatus
    ElMessage.success(nextStatus === 1 ? '账号已启用' : '账号已禁用')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '状态更新失败')
    await loadList()
  }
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
        <h2 class="aec-page-title">学生管理</h2>
        <p class="aec-page-subtitle">查看学生账号并管理访问权限</p>
      </div>
      <div class="aec-flex">
        <el-input
          v-model="keyword"
          placeholder="搜索账号 / 昵称"
          clearable
          class="student__search"
          @keyup.enter="onSearch"
          @clear="onSearch"
        />
        <el-button type="primary" @click="onSearch">搜索</el-button>
      </div>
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
        <template #lastLoginAt="{ row }">
          <span>{{ timeText(row.lastLoginAt) }}</span>
        </template>
        <template #createdAt="{ row }">
          <span>{{ timeText(row.createdAt) }}</span>
        </template>
        <template #status="{ row }">
          <div class="student__status">
            <el-switch
              :model-value="row.status === 1"
              active-text="正常"
              inactive-text="禁用"
              @change="(value: boolean | string | number) => onToggleStatus(row, value)"
            />
          </div>
        </template>
      </BaseTable>

      <EmptyState v-else description="暂无学生账号" />
    </div>
  </div>
</template>

<style scoped>
.student__search {
  width: 220px;
}

.student__status {
  display: flex;
  align-items: center;
  gap: var(--aec-space-xs);
}
</style>
