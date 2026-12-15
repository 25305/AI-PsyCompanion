<script setup lang="ts">
/**
 * 会话记录：查看全平台会话，并可按会话查看消息明细。
 */
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { ChatMessage, Conversation } from '@/types/chat'
import { listAdminConversations, listAdminMessages } from '@/api/admin'
import { formatDateTime, truncate } from '@/utils/format'
import BaseTable from '@/components/common/BaseTable.vue'
import PaginationBar from '@/components/common/PaginationBar.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

const columns = [
  { prop: 'title', label: '会话标题', minWidth: 200 },
  { prop: 'userId', label: '用户 ID', width: 100 },
  { prop: 'messageCount', label: '消息数', width: 100 },
  { label: '最近消息', width: 180, slot: 'lastMessageAt' },
  { label: '创建时间', width: 180, slot: 'createdAt' },
  { label: '操作', width: 130, slot: 'actions' }
]

const list = ref<Conversation[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const loading = ref(false)

const drawerVisible = ref(false)
const currentConversation = ref<Conversation | null>(null)
const messages = ref<ChatMessage[]>([])
const messageTotal = ref(0)
const messagePage = ref(1)
const messagePageSize = ref(20)
const messageLoading = ref(false)

/** 加载会话列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      keyword: keyword.value.trim() || undefined
    }
    const result = await listAdminConversations(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '会话记录加载失败')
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

/** 加载会话消息 */
async function loadMessages(): Promise<void> {
  const target = currentConversation.value
  if (!target) {
    return
  }
  messageLoading.value = true
  try {
    const result = await listAdminMessages(target.id, {
      page: messagePage.value,
      pageSize: messagePageSize.value
    })
    messages.value = result.list || []
    messageTotal.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '消息加载失败')
    messages.value = []
    messageTotal.value = 0
  } finally {
    messageLoading.value = false
  }
}

/** 打开消息抽屉 */
async function openMessages(row: Conversation): Promise<void> {
  currentConversation.value = row
  messagePage.value = 1
  messages.value = []
  drawerVisible.value = true
  await loadMessages()
}

function onMessagePageChange(value: number): void {
  messagePage.value = value
  void loadMessages()
}

function onMessagePageSizeChange(value: number): void {
  messagePageSize.value = value
  messagePage.value = 1
  void loadMessages()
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
        <h2 class="aec-page-title">会话记录</h2>
        <p class="aec-page-subtitle">用于风险回访与服务质量抽检</p>
      </div>
      <div class="aec-flex">
        <el-input
          v-model="keyword"
          placeholder="搜索会话标题"
          clearable
          class="record__search"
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
        <template #lastMessageAt="{ row }">
          <span>{{ timeText(row.lastMessageAt) }}</span>
        </template>
        <template #createdAt="{ row }">
          <span>{{ timeText(row.createdAt) }}</span>
        </template>
        <template #actions="{ row }">
          <el-button link type="primary" size="small" @click="openMessages(row)">查看消息</el-button>
        </template>
      </BaseTable>

      <EmptyState v-else description="暂无会话记录" />
    </div>

    <el-drawer v-model="drawerVisible" title="会话消息" size="560px">
      <template v-if="currentConversation">
        <h3 class="record__drawer-title">{{ currentConversation.title }}</h3>
        <p class="record__drawer-meta">
          共 {{ messageTotal }} 条消息 · 用户 ID {{ currentConversation.userId }}
        </p>

        <LoadingSkeleton v-if="messageLoading" :rows="4" />
        <template v-else>
          <ul v-if="messages.length > 0" class="record__messages">
            <li
              v-for="(item, index) in messages"
              :key="item.id || index"
              class="record__message"
              :class="{ 'is-assistant': item.role === 'assistant' }"
            >
              <div class="record__message-head">
                <span>{{ item.role === 'user' ? '用户' : item.role === 'assistant' ? 'AI' : item.role }}</span>
                <span class="record__message-time">{{ timeText(item.createdAt) }}</span>
              </div>
              <p class="record__message-content">{{ truncate(item.content, 200) }}</p>
              <el-tag v-if="item.riskLevel && item.riskLevel !== 'none'" size="small" type="danger" effect="plain">
                风险：{{ item.riskLevel }}
              </el-tag>
            </li>
          </ul>
          <EmptyState v-else description="该会话暂无消息" />

          <div v-if="messageTotal > messagePageSize" class="record__pager">
            <PaginationBar
              :total="messageTotal"
              :page="messagePage"
              :page-size="messagePageSize"
              :page-sizes="[20, 50, 100]"
              @update:page="onMessagePageChange"
              @update:page-size="onMessagePageSizeChange"
            />
          </div>
        </template>
      </template>
    </el-drawer>
  </div>
</template>

<style scoped>
.record__search {
  width: 220px;
}

.record__drawer-title {
  margin: 0;
  font-size: 16px;
  color: var(--aec-text);
}

.record__drawer-meta {
  margin: var(--aec-space-xs) 0 var(--aec-space-md);
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.record__messages {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--aec-space-sm);
}

.record__message {
  padding: var(--aec-space-sm) var(--aec-space-md);
  background: var(--aec-bg);
  border-radius: var(--aec-radius-sm);
}

.record__message.is-assistant {
  background: var(--aec-primary-soft);
}

.record__message-head {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--aec-text-secondary);
}

.record__message-content {
  margin: var(--aec-space-xs) 0;
  font-size: 13px;
  line-height: 1.7;
  color: var(--aec-text);
  white-space: pre-wrap;
}

.record__pager {
  display: flex;
  justify-content: flex-end;
  margin-top: var(--aec-space-md);
}
</style>
