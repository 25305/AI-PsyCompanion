/**
 * 情绪相关常量：情绪选项、颜色映射、强度分级、风险等级、压力来源与支持需求。
 * 情绪取值与后端保持一致（中文），便于直接用于筛选与展示。
 */

export interface EmotionOption {
  /** 情绪取值，与后端记录一致 */
  value: string
  /** 中文名称 */
  label: string
  /** 主题色 */
  color: string
  /** 表情符号 */
  emoji: string
}

/** 情绪选项：焦虑 / 抑郁 / 压力 / 愤怒 / 孤独 / 悲伤 / 开心 / 平静 / 迷茫 / 疲惫 */
export const EMOTION_OPTIONS: EmotionOption[] = [
  { value: '焦虑', label: '焦虑', color: '#f0a04b', emoji: '😰' },
  { value: '抑郁', label: '抑郁', color: '#7d7ab8', emoji: '😔' },
  { value: '压力', label: '压力', color: '#e58f8f', emoji: '😖' },
  { value: '愤怒', label: '愤怒', color: '#e06c6c', emoji: '😠' },
  { value: '孤独', label: '孤独', color: '#6f9bd1', emoji: '🥺' },
  { value: '悲伤', label: '悲伤', color: '#8d9bb5', emoji: '😢' },
  { value: '开心', label: '开心', color: '#f6c453', emoji: '😄' },
  { value: '平静', label: '平静', color: '#5fb39c', emoji: '😌' },
  { value: '迷茫', label: '迷茫', color: '#9aa7c7', emoji: '😶' },
  { value: '疲惫', label: '疲惫', color: '#b5a48f', emoji: '😪' }
]

/** 情绪 -> 颜色 映射 */
export const EMOTION_COLOR_MAP: Record<string, string> = EMOTION_OPTIONS.reduce<
  Record<string, string>
>((map, item) => {
  map[item.value] = item.color
  return map
}, {})

export interface IntensityLevel {
  /** 该档位的起始强度（0-1） */
  value: number
  label: string
  color: string
}

/** 情绪强度分级（分数区间起始值 -> 文案与颜色） */
export const INTENSITY_LEVELS: IntensityLevel[] = [
  { value: 0, label: '轻微', color: '#5fb39c' },
  { value: 0.34, label: '中等', color: '#f0a04b' },
  { value: 0.67, label: '强烈', color: '#e06c6c' }
]

export interface RiskLevelMeta {
  label: string
  color: string
}

/** 风险等级：none/low/medium/high（额外兼容后端的 critical） -> 文案与颜色 */
export const RISK_LEVEL_MAP: Record<string, RiskLevelMeta> = {
  none: { label: '无明显风险', color: '#5fb39c' },
  low: { label: '低风险', color: '#6f9bd1' },
  medium: { label: '中风险', color: '#f0a04b' },
  high: { label: '高风险', color: '#e06c6c' },
  critical: { label: '极高风险', color: '#d64545' }
}

/** 压力来源选项 */
export const STRESS_SOURCE_OPTIONS: string[] = [
  '学业',
  '人际',
  '家庭',
  '情感',
  '就业',
  '健康',
  '经济',
  '其他'
]

/** 期待的支持方式选项 */
export const SUPPORT_NEED_OPTIONS: string[] = [
  '情绪疏导',
  '认知调整',
  '行动建议',
  '资源推荐',
  '专业转介'
]
