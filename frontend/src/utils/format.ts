import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import relativeTime from 'dayjs/plugin/relativeTime'

dayjs.extend(relativeTime)
// 相对时间（几分钟前）使用中文
dayjs.locale('zh-cn')

/** 可格式化的时间输入 */
export type DateInput = string | number | Date | null | undefined

/** 格式化为 YYYY-MM-DD HH:mm */
export function formatDateTime(value: DateInput): string {
  if (!value) return ''
  const date = dayjs(value)
  return date.isValid() ? date.format('YYYY-MM-DD HH:mm') : ''
}

/** 格式化为 YYYY-MM-DD */
export function formatDate(value: DateInput): string {
  if (!value) return ''
  const date = dayjs(value)
  return date.isValid() ? date.format('YYYY-MM-DD') : ''
}

/** 格式化为相对时间，例如「3 分钟前」 */
export function formatRelativeTime(value: DateInput): string {
  if (!value) return ''
  const date = dayjs(value)
  return date.isValid() ? date.fromNow() : ''
}

/** 秒数格式化为 mm:ss（超过 1 小时为 h:mm:ss） */
export function formatDuration(seconds: number): string {
  const total = Number.isFinite(seconds) && seconds > 0 ? Math.floor(seconds) : 0
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const rest = total % 60
  const mm = String(minutes).padStart(2, '0')
  const ss = String(rest).padStart(2, '0')
  return hours > 0 ? `${hours}:${mm}:${ss}` : `${mm}:${ss}`
}

/** 文本截断，超出长度追加省略号 */
export function truncate(text: string, max: number): string {
  if (!text || max <= 0) return ''
  return text.length > max ? `${text.slice(0, max)}…` : text
}
