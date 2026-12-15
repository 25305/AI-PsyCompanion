// 表单校验工具：规则与后端约束保持一致（username 3-32 位、password 6-64 位）

/** 用户名：字母开头，允许字母/数字/下划线，长度 3-32 */
export function isValidUsername(value: string): boolean {
  return /^[A-Za-z][A-Za-z0-9_]{2,31}$/.test(value.trim())
}

/** 密码：长度 6-64 */
export function isValidPassword(value: string): boolean {
  return value.length >= 6 && value.length <= 64
}

/** 手机号：中国大陆 11 位 */
export function isValidPhone(value: string): boolean {
  return /^1[3-9]\d{9}$/.test(value.trim())
}

/** 邮箱 */
export function isValidEmail(value: string): boolean {
  return /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(value.trim())
}
