import type { PageResult, PageQuery } from '@/types/common'
import type {
  EmotionCategoryResult,
  EmotionRange,
  EmotionRecord,
  EmotionResult,
  EmotionTrendResult,
} from '@/types/emotion'

import { get, post } from './http'

/** 我的情绪记录（GET /emotions） */
export function listEmotionRecords(params: PageQuery = {}): Promise<PageResult<EmotionRecord>> {
  return get<PageResult<EmotionRecord>>('/emotions', { params })
}

/** 情绪记录详情（GET /emotions/{id}） */
export function getEmotionRecord(recordId: number): Promise<EmotionRecord> {
  return get<EmotionRecord>(`/emotions/${recordId}`)
}

/** 实时情绪分析（POST /emotions/analyze） */
export function analyzeEmotion(text: string): Promise<EmotionResult> {
  return post<EmotionResult>('/emotions/analyze', { text })
}

/** 情绪趋势（GET /stats/emotion-trend?range=week|month） */
export function getEmotionTrend(range: EmotionRange = 'week'): Promise<EmotionTrendResult> {
  return get<EmotionTrendResult>('/stats/emotion-trend', { params: { range } })
}

/** 情绪分类占比（GET /stats/emotion-category） */
export function getEmotionCategory(): Promise<EmotionCategoryResult> {
  return get<EmotionCategoryResult>('/stats/emotion-category')
}
