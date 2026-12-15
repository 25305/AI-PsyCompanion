/**
 * 角色相关常量：角色文案、标签类型与角色判断工具。
 */

/** 角色 -> 中文名称 */
export const ROLE_MAP: Record<string, string> = {
  admin: '管理员',
  counselor: '咨询师',
  student: '学生'
}

/** el-tag 支持的类型 */
export type RoleTagType = 'primary' | 'success' | 'info' | 'warning' | 'danger'

/** 角色 -> 标签类型 */
export const ROLE_TAG_TYPE: Record<string, RoleTagType> = {
  admin: 'danger',
  counselor: 'warning',
  student: 'primary'
}

/**
 * 判断当前角色是否命中给定角色列表。
 * @param role 当前角色
 * @param roles 允许的角色列表，为空表示不限制
 */
export function hasRole(role: string | null | undefined, roles: string[]): boolean {
  if (!roles.length) {
    return true
  }
  if (!role) {
    return false
  }
  return roles.includes(role)
}
