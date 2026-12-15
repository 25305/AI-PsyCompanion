<script setup lang="ts">
/**
 * 咨询师管理：列表、新增、编辑、删除。
 */
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import type { Counselor } from '@/types/admin'
import {
  createCounselor,
  deleteCounselor,
  listCounselors,
  updateCounselor
} from '@/api/admin'
import BaseTable from '@/components/common/BaseTable.vue'
import BaseFormDialog from '@/components/common/BaseFormDialog.vue'
import ConfirmDialog from '@/components/common/ConfirmDialog.vue'
import EmptyState from '@/components/common/EmptyState.vue'

interface CounselorForm {
  userId: number
  realName: string
  title: string
  specialty: string
  introduction: string
  availableTime: string
  status: number
}

const columns = [
  { prop: 'realName', label: '姓名', width: 120 },
  { prop: 'title', label: '职称', width: 120 },
  { prop: 'specialty', label: '擅长领域', minWidth: 200 },
  { label: '可预约时间', width: 180, slot: 'availableTime' },
  { label: '状态', width: 100, slot: 'status' },
  { label: '操作', width: 150, slot: 'actions' }
]

const list = ref<Counselor[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const keyword = ref('')
const loading = ref(false)

const dialogVisible = ref(false)
const dialogLoading = ref(false)
const editingId = ref<number | null>(null)

const deleteVisible = ref(false)
const currentRow = ref<Counselor | null>(null)

const form = reactive<CounselorForm>({
  userId: 0,
  realName: '',
  title: '',
  specialty: '',
  introduction: '',
  availableTime: '',
  status: 1
})

/** 加载咨询师列表 */
async function loadList(): Promise<void> {
  loading.value = true
  try {
    const query = {
      page: page.value,
      pageSize: pageSize.value,
      keyword: keyword.value.trim() || undefined
    }
    const result = await listCounselors(query)
    list.value = result.list || []
    total.value = result.total || 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '咨询师列表加载失败')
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
  form.userId = 0
  form.realName = ''
  form.title = ''
  form.specialty = ''
  form.introduction = ''
  form.availableTime = ''
  form.status = 1
}

/** 新增 */
function openCreate(): void {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

/** 编辑 */
function openEdit(row: Counselor): void {
  editingId.value = row.id
  form.userId = row.userId
  form.realName = row.realName
  form.title = row.title || ''
  form.specialty = row.specialty || ''
  form.introduction = row.introduction || ''
  form.availableTime = row.availableTime || ''
  form.status = row.status
  dialogVisible.value = true
}

/** 提交表单 */
async function submitForm(): Promise<void> {
  if (!form.realName.trim()) {
    ElMessage.warning('请填写咨询师姓名')
    return
  }
  dialogLoading.value = true
  try {
    const id = editingId.value
    if (id === null) {
      if (!form.userId) {
        ElMessage.warning('请填写关联的用户 ID')
        return
      }
      await createCounselor({
        userId: form.userId,
        realName: form.realName.trim(),
        title: form.title || undefined,
        specialty: form.specialty || undefined,
        introduction: form.introduction || undefined,
        availableTime: form.availableTime || undefined,
        status: form.status
      })
      ElMessage.success('咨询师已创建')
    } else {
      await updateCounselor(id, {
        realName: form.realName.trim(),
        title: form.title || undefined,
        specialty: form.specialty || undefined,
        introduction: form.introduction || undefined,
        availableTime: form.availableTime || undefined,
        status: form.status
      })
      ElMessage.success('咨询师已更新')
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
function openDelete(row: Counselor): void {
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
    await deleteCounselor(target.id)
    ElMessage.success('咨询师已删除')
    if (list.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    await loadList()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

onMounted(() => {
  void loadList()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">咨询师管理</h2>
        <p class="aec-page-subtitle">维护咨询师档案与可预约状态</p>
      </div>
      <div class="aec-flex">
        <el-input
          v-model="keyword"
          placeholder="搜索姓名 / 擅长领域"
          clearable
          class="counselor__search"
          @keyup.enter="onSearch"
          @clear="onSearch"
        />
        <el-button type="primary" @click="onSearch">搜索</el-button>
        <el-button type="primary" plain @click="openCreate">新增咨询师</el-button>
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
        <template #availableTime="{ row }">
          <span>{{ row.availableTime || '未设置' }}</span>
        </template>
        <template #status="{ row }">
          <el-tag size="small" :type="row.status === 1 ? 'success' : 'info'">
            {{ row.status === 1 ? '可预约' : '停用' }}
          </el-tag>
        </template>
        <template #actions="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="openDelete(row)">删除</el-button>
        </template>
      </BaseTable>

      <EmptyState v-else description="暂无咨询师档案">
        <template #actions>
          <el-button type="primary" @click="openCreate">新增咨询师</el-button>
        </template>
      </EmptyState>
    </div>

    <BaseFormDialog
      v-model="dialogVisible"
      :title="editingId === null ? '新增咨询师' : '编辑咨询师'"
      :loading="dialogLoading"
      width="560px"
      @submit="submitForm"
    >
      <el-form label-width="100px">
        <el-form-item label="关联用户 ID" required>
          <el-input-number v-model="form.userId" :min="0" :disabled="editingId !== null" />
        </el-form-item>
        <el-form-item label="姓名" required>
          <el-input v-model="form.realName" maxlength="64" placeholder="咨询师真实姓名" />
        </el-form-item>
        <el-form-item label="职称">
          <el-input v-model="form.title" maxlength="64" placeholder="如：国家二级心理咨询师" />
        </el-form-item>
        <el-form-item label="擅长领域">
          <el-input v-model="form.specialty" maxlength="255" placeholder="如：焦虑、人际关系" />
        </el-form-item>
        <el-form-item label="可预约时间">
          <el-input v-model="form.availableTime" maxlength="255" placeholder="如：周一至周五 14:00-18:00" />
        </el-form-item>
        <el-form-item label="个人简介">
          <el-input v-model="form.introduction" type="textarea" :rows="3" placeholder="简要介绍" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status">
            <el-option label="可预约" :value="1" />
            <el-option label="停用" :value="0" />
          </el-select>
        </el-form-item>
      </el-form>
    </BaseFormDialog>

    <ConfirmDialog
      v-model="deleteVisible"
      title="删除咨询师"
      type="danger"
      content="删除后该咨询师档案将无法恢复，确定继续吗？"
      confirm-text="删除"
      @confirm="confirmDelete"
    />
  </div>
</template>

<style scoped>
.counselor__search {
  width: 220px;
}
</style>
