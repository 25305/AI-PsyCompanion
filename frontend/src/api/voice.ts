/**
 * 语音能力封装。
 *
 * 后端 POST /voice/synthesize 成功时直接返回 audio/mpeg 二进制流，
 * 失败时（如未配置 TTS）返回统一 JSON 错误体；axios 响应拦截器面向
 * { code, message, data } 设计，不适合处理二进制，因此这里参照 SSE
 * 封装使用 fetch 单独处理，并自动附加 Bearer 令牌。
 */
import { getToken } from '@/utils/auth'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

/**
 * 把指定消息合成为语音，返回可直接交给 <audio> 播放的 ObjectURL。
 * 调用方在不再播放时需要调用 revokeVoiceUrl() 释放内存。
 */
export async function synthesizeMessageVoice(
  messageId: number,
  text: string,
): Promise<string> {
  const token = getToken()
  const response = await fetch(`${API_BASE_URL}/voice/synthesize`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'audio/mpeg',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ messageId, text }),
  })

  const contentType = response.headers.get('content-type') || ''

  // 业务错误 / 鉴权错误：后端返回 JSON，提取中文提示
  if (contentType.includes('application/json')) {
    const payload = (await response.json().catch(() => null)) as
      | { code?: number; message?: string }
      | null
    throw new Error(payload?.message || `语音合成失败（HTTP ${response.status}）`)
  }

  if (!response.ok) {
    throw new Error(`语音合成失败（HTTP ${response.status}）`)
  }

  const blob = await response.blob()
  if (!blob || blob.size === 0) {
    throw new Error('语音内容为空，请稍后重试')
  }
  return URL.createObjectURL(blob)
}

/** 释放语音 ObjectURL */
export function revokeVoiceUrl(url: string | null): void {
  if (url && url.startsWith('blob:')) {
    URL.revokeObjectURL(url)
  }
}
