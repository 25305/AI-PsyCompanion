import type { PageQuery } from './common'
import type { UserInfo } from './auth'

/** 运营看板统计（后端 /admin/dashboard 返回字段） */
export interface AdminDashboard {
  totalUsers: number
  totalStudents: number
  totalCounselors: number
  totalConversations: number
  totalMessages: number
  totalDiaries: number
  totalEmotionRecords: number
  riskCount: number
}

/** 咨询师档案（后端 CounselorOut） */
export interface Counselor {
  id: number
  userId: number
  realName: string
  title?: string | null
  specialty?: string | null
  introduction?: string | null
  avatar?: string | null
  availableTime?: string | null
  status: number
}

/** 咨询师新增/编辑请求体（新增时 userId 必填，编辑时后端忽略 userId） */
export interface CounselorPayload {
  userId?: number
  realName: string
  title?: string
  specialty?: string
  introduction?: string
  avatar?: string
  availableTime?: string
  status?: number
}

/** 学生列表项：直接复用用户信息结构 */
export type StudentItem = UserInfo

/** 学生列表查询参数 */
export interface AdminStudentQuery extends PageQuery {
  keyword?: string
}

/** 管理端会话列表查询参数 */
export interface AdminConversationQuery extends PageQuery {
  keyword?: string
}

/** 管理端情绪档案项：字段取自后端 /admin/emotion-archive 手工拼装的字典 */
export interface EmotionArchiveItem {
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
}

/** 情绪档案查询参数（注意后端参数名为 userId / startDate / endDate） */
export interface EmotionArchiveQuery extends PageQuery {
  userId?: number
  startDate?: string
  endDate?: string
}

/** 管理端新增资源请求体（后端 ResourceCreate） */
export interface AdminResourcePayload {
  title: string
  category: string
  type?: string
  summary?: string
  content?: string
  coverUrl?: string
  url?: string
  duration?: number
  tags?: string
  status?: number
}

/** 管理端更新资源请求体（后端 ResourceUpdate，字段全部可选） */
export interface AdminResourceUpdatePayload {
  title?: string
  category?: string
  type?: string
  summary?: string
  content?: string
  coverUrl?: string
  url?: string
  duration?: number
  tags?: string
  status?: number
}
