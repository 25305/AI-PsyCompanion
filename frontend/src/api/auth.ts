import type {
  ChangePasswordPayload,
  LoginPayload,
  LoginResult,
  RegisterPayload,
  UserInfo,
} from '@/types/auth'

import { get, post, put } from './http'

/** 注册（POST /auth/register） */
export function register(payload: RegisterPayload): Promise<UserInfo> {
  return post<UserInfo>('/auth/register', payload)
}

/** 登录（POST /auth/login） */
export function login(payload: LoginPayload): Promise<LoginResult> {
  return post<LoginResult>('/auth/login', payload)
}

/** 登出（POST /auth/logout） */
export function logout(): Promise<null> {
  return post<null>('/auth/logout')
}

/** 当前登录用户（GET /auth/me） */
export function getMe(): Promise<UserInfo> {
  return get<UserInfo>('/auth/me')
}

/** 修改密码（PUT /auth/password） */
export function changePassword(payload: ChangePasswordPayload): Promise<null> {
  return put<null>('/auth/password', payload)
}
