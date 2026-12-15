/** 情绪识别结果（后端 EmotionResult） */
export interface EmotionResult {
  emotion: string
  intensity: number
  stressSource?: string | null
  supportNeed?: string | null
  riskLevel: string
  reason: string
}

/** 情绪记录（后端 EmotionRecordOut） */
export interface EmotionRecord {
  id: number
  userId: number
  diaryId?: number | null
  conversationId?: number | null
  messageId?: number | null
  emotion: string
  intensity: number
  stressSource?: string | null
  supportNeed?: string | null
  source: string
  recordedAt?: string | null
  createdAt?: string | null
}

/** 趋势图数据点（后端 EmotionTrendPoint） */
export interface EmotionTrendPoint {
  date: string
  score: number
  count: number
}

/** 情绪趋势结果（后端 EmotionTrendResult） */
export interface EmotionTrendResult {
  range: string
  points: EmotionTrendPoint[]
}

/** 情绪分类占比项（后端 EmotionCategoryItem） */
export interface EmotionCategoryItem {
  emotion: string
  count: number
  percent: number
}

/** 情绪分类占比结果（后端 EmotionCategoryResult） */
export interface EmotionCategoryResult {
  items: EmotionCategoryItem[]
  total: number
}

/** 统计区间：后端 /stats/emotion-trend 只接受 week / month */
export type EmotionRange = 'week' | 'month'
