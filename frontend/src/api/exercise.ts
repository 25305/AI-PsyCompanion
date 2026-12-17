/**
 * 放松练习记录。
 *
 * 说明：后端目前仅提供 exercise_record 数据模型（models/exercise_record.py），
 * 尚未暴露 /exercise 路由，因此前端先用 localStorage 保存练习完成记录，
 * 满足「完成记录提交 + 练习历史展示」的演示闭环；待后端补齐接口后，
 * 只需把下面三个函数替换为 http 调用，页面与组件无需改动。
 */

/** 一条练习完成记录（字段与练习页提交结构保持一致） */
export interface ExerciseRecord {
  /** 本地生成的唯一标识 */
  id: string
  /** 练习类型标识，如 breath-478 / mindful-3min */
  type: string
  /** 练习名称，如「4-7-8 呼吸」 */
  name: string
  /** 计划练习时长（秒） */
  duration: number
  /** 实际练习时长（秒），未记录时回退为 duration */
  elapsed?: number
  /** 练习前紧张程度（0-100） */
  scoreBefore: number
  /** 练习后紧张程度（0-100） */
  scoreAfter: number
  /** 完成时间，ISO 字符串 */
  createdAt: string
}

/** 新增记录入参：id 与完成时间可由调用方传入，缺省时内部生成 */
export type ExerciseRecordInput = Omit<ExerciseRecord, 'id' | 'createdAt'> & {
  id?: string
  createdAt?: string
}

const STORAGE_KEY = 'aec_exercise_records'

/** 读取全部本地练习记录（按完成时间倒序） */
export function listExerciseRecords(): ExerciseRecord[] {
  const raw = localStorage.getItem(STORAGE_KEY)
  if (!raw) return []
  try {
    const parsed = JSON.parse(raw) as ExerciseRecord[]
    if (!Array.isArray(parsed)) return []
    return [...parsed].sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1))
  } catch {
    localStorage.removeItem(STORAGE_KEY)
    return []
  }
}

/** 保存一条练习记录 */
export function saveExerciseRecord(record: ExerciseRecordInput): ExerciseRecord {
  const item: ExerciseRecord = {
    id: record.id ?? `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    type: record.type,
    name: record.name,
    duration: record.duration,
    elapsed: record.elapsed,
    scoreBefore: record.scoreBefore,
    scoreAfter: record.scoreAfter,
    createdAt: record.createdAt ?? new Date().toISOString(),
  }
  const records = listExerciseRecords()
  records.unshift(item)
  localStorage.setItem(STORAGE_KEY, JSON.stringify(records))
  return item
}

/** 清空本地练习记录 */
export function clearExerciseRecords(): void {
  localStorage.removeItem(STORAGE_KEY)
}
