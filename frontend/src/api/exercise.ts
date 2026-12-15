/**
 * 放松练习记录。
 *
 * TODO: 后端暂未提供 /exercise 相关接口（models/exercise_record.py 仅有数据模型，
 * 未暴露路由），因此前端先用 localStorage 做本地记录，待后端补齐后再替换为接口调用。
 */

/** 本地练习记录 */
export interface ExerciseRecord {
  /** 本地生成的自增标识 */
  id: string
  /** 练习类型，如 breathing / meditation */
  type: string
  /** 练习名称 */
  title: string
  /** 练习时长（秒） */
  duration: number
  /** 完成时间，ISO 字符串 */
  completedAt: string
}

/** 新增记录时的入参（id 与 completedAt 由内部生成） */
export type ExerciseRecordInput = Omit<ExerciseRecord, 'id' | 'completedAt'> & {
  completedAt?: string
}

const STORAGE_KEY = 'aec_exercise_records'

/** 读取全部本地练习记录（按完成时间倒序） */
export function listExerciseRecords(): ExerciseRecord[] {
  const raw = localStorage.getItem(STORAGE_KEY)
  if (!raw) return []
  try {
    const parsed = JSON.parse(raw) as ExerciseRecord[]
    if (!Array.isArray(parsed)) return []
    return [...parsed].sort((a, b) => (a.completedAt < b.completedAt ? 1 : -1))
  } catch {
    localStorage.removeItem(STORAGE_KEY)
    return []
  }
}

/** 保存一条练习记录 */
export function saveExerciseRecord(record: ExerciseRecordInput): ExerciseRecord {
  const item: ExerciseRecord = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    type: record.type,
    title: record.title,
    duration: record.duration,
    completedAt: record.completedAt ?? new Date().toISOString(),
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
