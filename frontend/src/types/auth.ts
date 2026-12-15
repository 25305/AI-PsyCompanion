/** 用户角色：与后端 users.role 取值一致 */
export type UserRole = 'admin' | 'counselor' | 'student'

/** 登录请求体 */
export interface LoginPayload {
  username: string
  password: string
}

/** 注册请求体（后端 RegisterRequest） */
export interface RegisterPayload {
  username: string
  password: string
  nickname?: string
  email?: string
  phone?: string
  role?: 'student' | 'counselor'
}

/** 用户信息（后端 UserOut，字段为 camelCase alias） */
export interface UserInfo {
  id: number
  username: string
  nickname: string
  email?: string | null
  phone?: string | null
  role: UserRole
  avatar?: string | null
  gender: number
  age?: number | null
  status: number
  lastLoginAt?: string | null
  createdAt?: string | null
}

/** 登录成功返回（后端 TokenResponse） */
export interface LoginResult {
  token: string
  tokenType: string
  expiresIn: number
  user: UserInfo
}

/** 修改密码请求体（后端 ChangePasswordRequest） */
export interface ChangePasswordPayload {
  oldPassword: string
  newPassword: string
}
