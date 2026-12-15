<script setup lang="ts">
/**
 * 资源管理：心理资源的列表、新增、编辑与删除。
 */
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { Resource } from '@/types/resource'
import {
  createResource,
  deleteResource,
  listAdminResources,
  updateResource
} from '@/api/admin'
import { truncate } from '@/utils/format'
import BaseTable from '@/components/common/BaseTable.vue'
import BaseFormDialog from '@/components/common/BaseFormDialog.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import EmptyState from '@/components/common/EmptyState.vue'

interface ResourceForm {
  title: string
  category: string
  type: string
  summary: string
  content: string
  url: string
  duration: number
  tags: string
  status: number
}

/** 资源类型选项 */
const TYPE_OPTIONS = [
  { value: 'article', label: '图文' },
  { value: 'video', label: '视频' },
  { value: 'audio', label: '音频' },
  { value: 'course', label: '课程' }
]

const TYPE_TEXT: Record<string, string> = {
  article: '图文',
  video: '视频',
  audio: '音频',
  course: '课程'
}

const columns = [
  { prop: 'title', label: '标题', minWidth: 200 },
  { prop: 'category', label: '分类', width: 120 },
  { label: '类型', width: 90, slot: 'type' },
  { label: '摘要', minWidth: 200, slot: 'summary' },
  { prop: 'viewCount', label: '浏览量', width: 100 },
  { label: '状态', width: 90, slot: 'status' },
  { label: '操作', width: 150, slot: 'actions' }
]

const list = ref<Resource[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const loading = ref(false)

const dialogVisible = ref(false)
const dialogLoading = ref(false)
const editingId = ref<number | null>(null)

const deleteVisible = ref(false)
const currentRow = ref<Resource | null>(null)

const form = reactive<ResourceForm>({
  title: '',
  category: '',
  type: 'article',
  summary: '',
  content: '',
  url: '',
  duration: 0,
  tags: '',
  status: 1
})

/** 加载资源列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      keyword: keyword.value.trim() || undefined
    }
    const result = await listAdminResources(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '资源列表加载失败')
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

/** 重置表单 */
function resetForm(): void {
  form.title = ''
  form.category = ''
  form.type = 'article'
  form.summary = ''
  form.content = ''
  form.url = ''
  form.duration = 0
  form.tags = ''
  form.status = 1
}

/** 新增 */
function openCreate(): void {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

/** 编辑 */
function openEdit(row: Resource): void {
  editingId.value = row.id
  form.title = row.title
  form.category = row.category
  form.type = row.type || 'article'
  form.summary = row.summary || ''
  form.content = row.content || ''
  form.url = row.url || ''
  form.duration = Number(row.duration) || 0
  form.tags = row.tags || ''
  form.status = row.status
  dialogVisible.value = true
}

/** 提交表单 */
async function submitForm(): Promise<void> {
  if (!form.title.trim()) {
    ElMessage.warning('请填写资源标题')
    return
  }
  if (!form.category.trim()) {
    ElMessage.warning('请填写资源分类')
    return
  }

  const payload = {
    title: form.title.trim(),
    category: form.category.trim(),
    type: form.type,
    summary: form.summary || undefined,
    content: form.content || undefined,
    url: form.url || undefined,
    duration: Number(form.duration) || 0,
    tags: form.tags || undefined,
    status: form.status
  }

  dialogLoading.value = true
  try {
    const id = editingId.value
    if (id === null) {
      await createResource(payload)
      ElMessage.success('资源已创建')
    } else {
      await updateResource(id, payload)
      ElMessage.success('资源已更新')
    }
    dialogVisible.value = false
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    dialogLoading.value = false
  }
}

/** 打开删除确认 */
function openDelete(row: Resource): void {
  currentRow.value = row
  deleteVisible.value = true
}

/** 确认删除 */
async function confirmDelete(): Promise<void> {
  const target = currentRow.value
  if (!target) {
    return
  }
  try {
    await deleteResource(target.id)
    ElMessage.success('资源已删除')
    if (list.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

function typeText(value: string): string {
  return TYPE_TEXT[value] || value
}

onMounted(() => {
  void loadList()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">资源管理</h2>
        <p class="aec-page-subtitle">维护心理科普内容与练习资源</p>
      </div>
      <div class="aec-flex">
        <el-input
          v-model="keyword"
          placeholder="搜索资源标题"
          clearable
          class="resource__search"
          @keyup.enter="onSearch"
          @clear="onSearch"
        />
        <el-button type="primary" @click="onSearch">搜索</el-button>
        <el-button type="primary" plain @click="openCreate">新增资源</el-button>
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
        <template #type="{ row }">
          <span>{{ typeText(row.type) }}</span>
        </template>
        <template #summary="{ row }">
          <span>{{ truncate(row.summary || '-', 40) }}</span>
        </template>
        <template #status="{ row }">
          <el-tag size="small" :type="row.status === 1 ? 'success' : 'info'">
            {{ row.status === 1 ? '已上架' : '已下架' }}
          </el-tag>
        </template>
        <template #actions="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="openDelete(row)">删除</el-button>
        </template>
      </BaseTable>

      <EmptyState v-else description="暂无资源，先新增一条吧">
        <template #actions>
          <el-button type="primary" @click="openCreate">新增资源</el-button>
        </template>
      </EmptyState>
    </div>

    <BaseFormDialog
      v-model="dialogVisible"
      :title="editingId === null ? '新增资源' : '编辑资源'"
      :loading="dialogLoading"
      width="640px"
      @submit="submitForm"
    >
      <el-form label-width="88px">
        <el-form-item label="标题" required>
          <el-input v-model="form.title" maxlength="128" placeholder="资源标题" />
        </el-form-item>
        <el-form-item label="分类" required>
          <el-input v-model="form.category" maxlength="32" placeholder="如：情绪管理" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.type">
            <el-option v-for="item in TYPE_OPTIONS" :key="item.value" :label="item.label" :value="item.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="摘要">
          <el-input v-model="form.summary" maxlength="255" placeholder="一句话摘要" />
        </el-form-item>
        <el-form-item label="内容">
          <el-input v-model="form.content" type="textarea" :rows="4" placeholder="正文内容" />
        </el-form-item>
        <el-form-item label="链接">
          <el-input v-model="form.url" maxlength="255" placeholder="外部链接地址" />
        </el-form-item>
        <el-form-item label="时长(秒)">
          <el-input-number v-model="form.duration" :min="0" />
        </el-form-item>
        <el-form-item label="标签">
          <el-input v-model="form.tags" maxlength="255" placeholder="多个标签用英文逗号分隔" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status">
            <el-option label="上架" :value="1" />
            <el-option label="下架" :value="0" />
          </el-select>
        </el-form-item>
      </el-form>
    </BaseFormDialog>

    <ConfirmDialog
      v-model="deleteVisible"
      title="删除资源"
      type="danger"
      content="删除后资源将无法恢复，确定继续吗？"
      confirm-text="删除"
      @confirm="confirmDelete"
    />
  </div>
</template>

<style scoped>
.resource__search {
  width: 220px;
}
</style>
