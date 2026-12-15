import type { PageResult } from '@/types/common'
import type {
  Diary,
  DiaryCreatePayload,
  DiaryQueryParams,
  DiaryUpdatePayload,
} from '@/types/diary'

import { del, get, post, put } from './http'

/** 我的日记列表（GET /diaries） */
export function listDiaries(params: DiaryQueryParams = {}): Promise<PageResult<Diary>> {
  return get<PageResult<Diary>>('/diaries', { params })
}

/** 写日记（POST /diaries） */
export function createDiary(payload: DiaryCreatePayload): Promise<Diary> {
  return post<Diary>('/diaries', payload)
}

/** 日记详情（GET /diaries/{id}） */
export function getDiary(diaryId: number): Promise<Diary> {
  return get<Diary>(`/diaries/${diaryId}`)
}

/** 编辑日记（PUT /diaries/{id}） */
export function updateDiary(diaryId: number, payload: DiaryUpdatePayload): Promise<Diary> {
  return put<Diary>(`/diaries/${diaryId}`, payload)
}

/** 删除日记（DELETE /diaries/{id}） */
export function deleteDiary(diaryId: number): Promise<null> {
  return del<null>(`/diaries/${diaryId}`)
}
