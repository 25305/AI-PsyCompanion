import type { PageQuery } from './common'

/** 情绪日记（后端 DiaryOut） */
export interface Diary {
  id: number
  userId: number
  title: string
  content: string
  emotionPrimary: string
  emotionSecondary?: string | null
  intensity: number
  stressSource?: string | null
  supportNeed?: string | null
  triggerEvent?: string | null
  tags?: string | null
  diaryDate?: string | null
  createdAt?: string | null
  updatedAt?: string | null
}

/** 新建日记请求体（后端 DiaryCreate，diaryDate 必填，格式 YYYY-MM-DD） */
export interface DiaryCreatePayload {
  title: string
  content: string
  emotionPrimary?: string
  emotionSecondary?: string
  intensity?: number
  stressSource?: string
  supportNeed?: string
  triggerEvent?: string
  tags?: string
  diaryDate: string
}

/** 更新日记请求体（后端 DiaryUpdate，字段全部可选） */
export interface DiaryUpdatePayload {
  title?: string
  content?: string
  emotionPrimary?: string
  emotionSecondary?: string
  intensity?: number
  stressSource?: string
  supportNeed?: string
  triggerEvent?: string
  tags?: string
  diaryDate?: string
}

/** 日记列表查询参数：后端 /diaries 仅支持 page/pageSize/emotion/startDate/endDate */
export interface DiaryQueryParams extends PageQuery {
  emotion?: string
  startDate?: string
  endDate?: string
}
