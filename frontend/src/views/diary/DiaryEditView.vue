<script setup lang="ts">
/**
 * 日记编辑页：新建与编辑共用，依据路由参数 id 判断。
 */
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import type { DiaryCreatePayload } from '@/types/diary'
import { createDiary, getDiary, updateDiary } from '@/api/diary'
import DiaryForm from '@/components/diary/DiaryForm.vue'
import LoadingSkeleton from '@/components/common/LoadingSkeleton.vue'

const route = useRoute()
const router = useRouter()

/** 今天日期 YYYY-MM-DD */
function today(): string {
  const now = new Date()
  const month = `${now.getMonth() + 1}`.padStart(2, '0')
  const day = `${now.getDate()}`.padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

const form = ref<DiaryCreatePayload>({
  title: '',
  content: '',
  emotionPrimary: undefined,
  emotionSecondary: undefined,
  intensity: 0.5,
  stressSource: undefined,
  supportNeed: undefined,
  triggerEvent: undefined,
  tags: undefined,
  diaryDate: today()
})

const loading = ref(false)
const saving = ref(false)

/** 日记 ID，为空表示新建 */
const diaryId = computed<number | null>(() => {
  const id = route.params.id
  const raw = Array.isArray(id) ? id[0] : id
  if (!raw) {
    return null
  }
  const parsed = Number(raw)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : null
})

const isEdit = computed(() => diaryId.value !== null)

/** 加载日记详情 */
async function loadDiary(): Promise<void> {
  const id = diaryId.value
  if (id === null) {
    return
  }
  loading.value = true
  try {
    const diary = await getDiary(id)
    form.value = {
      title: diary.title,
      content: diary.content,
      emotionPrimary: diary.emotionPrimary || undefined,
      emotionSecondary: diary.emotionSecondary || undefined,
      intensity: Number(diary.intensity) || 0,
      stressSource: diary.stressSource || undefined,
      supportNeed: diary.supportNeed || undefined,
      triggerEvent: diary.triggerEvent || undefined,
      tags: diary.tags || undefined,
      diaryDate: diary.diaryDate || today()
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '日记加载失败')
  } finally {
    loading.value = false
  }
}

/** 保存 */
async function onSave(): Promise<void> {
  if (!form.value.title.trim()) {
    ElMessage.warning('请填写日记标题')
    return
  }
  if (!form.value.content.trim()) {
    ElMessage.warning('请填写日记内容')
    return
  }

  saving.value = true
  try {
    const id = diaryId.value
    if (id === null) {
      await createDiary(form.value)
      ElMessage.success('日记已保存')
    } else {
      await updateDiary(id, form.value)
      ElMessage.success('日记已更新')
    }
    await router.push('/diary')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败，请稍后重试')
  } finally {
    saving.value = false
  }
}

/** 取消返回列表 */
function onCancel(): void {
  void router.push('/diary')
}

onMounted(() => {
  void loadDiary()
})
</script>

<template>
  <div class="aec-page">
    <div class="aec-page-header">
      <div>
        <h2 class="aec-page-title">{{ isEdit ? '编辑日记' : '写日记' }}</h2>
        <p class="aec-page-subtitle">越具体地描述感受，越容易看见自己的情绪模式</p>
      </div>
      <el-button @click="onCancel">返回列表</el-button>
    </div>

    <div class="aec-card">
      <LoadingSkeleton v-if="loading" :rows="6" />
      <DiaryForm v-else v-model="form" :loading="saving" @submit="onSave">
        <template #actions>
          <el-button :disabled="saving" @click="onCancel">取消</el-button>
        </template>
      </DiaryForm>
    </div>
  </div>
</template>

<style scoped>
.aec-card {
  padding: var(--aec-space-lg);
}
</style>
