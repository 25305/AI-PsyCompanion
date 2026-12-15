<script setup lang="ts">
/**
 * 会话历史：搜索、重命名、删除，点击进入对话。
 */
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { Conversation } from '@/types/chat'
import {
  listConversations,
  updateConversation,
  deleteConversation
} from '@/api/conversation'
import { formatDateTime } from '@/utils/format'
import BaseTable from '@/components/common/BaseTable.vue'
import BaseFormDialog from '@/components/common/BaseFormDialog.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import EmptyState from '@/components/common/EmptyState.vue'

const router = useRouter()

const columns = [
  { prop: 'title', label: '会话标题', minWidth: 200 },
  { prop: 'messageCount', label: '消息数', width: 100 },
  { label: '最近对话', width: 180, slot: 'lastMessageAt' },
  { label: '创建时间', width: 180, slot: 'createdAt' },
  { label: '操作', width: 200, slot: 'actions' }
]

const list = ref<Conversation[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const loading = ref(false)

const renameVisible = ref(false)
const renameLoading = ref(false)
const renameTitle = ref('')
const currentConversation = ref<Conversation | null>(null)

const deleteVisible = ref(false)

/** 加载会话列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      keyword: keyword.value.trim() || undefined
    }
    const result = await listConversations(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '会话列表加载失败')
    list.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

/** 搜索 */
function onSearch(): void {
  page.value = 1
  void loadList()
}

/** 页码变化 */
function onPageChange(value: number): void {
  page.value = value
  void loadList()
}

/** 每页条数变化 */
function onPageSizeChange(value: number): void {
  pageSize.value = value
  page.value = 1
  void loadList()
}

/** 进入对话 */
function openConversation(row: Conversation): void {
  void router.push({ path: '/chat', query: { conversationId: String(row.id) } })
}

/** 打开重命名 */
function openRename(row: Conversation): void {
  currentConversation.value = row
  renameTitle.value = row.title
  renameVisible.value = true
}

/** 提交重命名 */
async function submitRename(): Promise<void> {
  const target = currentConversation.value
  if (!target) {
    return
  }
  if (!renameTitle.value.trim()) {
    ElMessage.warning('会话标题不能为空')
    return
  }
  renameLoading.value = true
  try {
    await updateConversation(target.id, { title: renameTitle.value.trim() })
    ElMessage.success('会话已重命名')
    renameVisible.value = false
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '重命名失败')
  } finally {
    renameLoading.value = false
  }
}

/** 打开删除确认 */
function openDelete(row: Conversation): void {
  currentConversation.value = row
  deleteVisible.value = true
}

/** 确认删除 */
async function confirmDelete(): Promise<void> {
  const target = currentConversation.value
  if (!target) {
    return
  }
  try {
    await deleteConversation(target.id)
    ElMessage.success('会话已删除')
    if (list.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

/** 时间格式化 */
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
        <h2 class="aec-page-title">会话历史</h2>
        <p class="aec-page-subtitle">回看每一次倾诉，也可以继续之前的话题</p>
      </div>
      <div class="aec-flex">
        <el-input
          v-model="keyword"
          placeholder="搜索会话标题"
          clearable
          class="conversation-history__search"
          @keyup.enter="onSearch"
          @clear="onSearch"
        />
        <el-button type="primary" @click="onSearch">搜索</el-button>
        <el-button @click="router.push('/chat')">开始新对话</el-button>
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
        <template #lastMessageAt="{ row }">
          <span>{{ timeText(row.lastMessageAt) }}</span>
        </template>
        <template #createdAt="{ row }">
          <span>{{ timeText(row.createdAt) }}</span>
        </template>
        <template #actions="{ row }">
          <el-button link type="primary" size="small" @click="openConversation(row)">继续对话</el-button>
          <el-button link size="small" @click="openRename(row)">重命名</el-button>
          <el-button link type="danger" size="small" @click="openDelete(row)">删除</el-button>
        </template>
      </BaseTable>

      <EmptyState v-else description="还没有会话记录，去和 AI 聊聊吧">
        <template #actions>
          <el-button type="primary" @click="router.push('/chat')">开始对话</el-button>
        </template>
      </EmptyState>
    </div>

    <BaseFormDialog
      v-model="renameVisible"
      title="重命名会话"
      :loading="renameLoading"
      @submit="submitRename"
    >
      <el-form label-width="72px">
        <el-form-item label="标题">
          <el-input v-model="renameTitle" maxlength="128" placeholder="请输入会话标题" />
        </el-form-item>
      </el-form>
    </BaseFormDialog>

    <ConfirmDialog
      v-model="deleteVisible"
      title="删除会话"
      type="danger"
      content="删除后该会话及其消息将无法恢复，确定继续吗？"
      confirm-text="删除"
      @confirm="confirmDelete"
    />
  </div>
</template>

<style scoped>
.conversation-history__search {
  width: 220px;
}
</style>
