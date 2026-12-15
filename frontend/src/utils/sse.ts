/**
 * SSE（Server-Sent Events）流式请求封装。
 *
 * 后端 /api/v1/chat/stream 逐条下发形如：
 *   event: delta
 *   data: {"content":"..."}
 *   <空行>
 * 这里用 fetch + ReadableStream 自行解析，按空行分批，兼容 \r\n 与心跳注释行。
 */

export interface SSEStreamOptions {
  /** 完整请求地址（已含 /api/v1 前缀） */
  url: string
  /** 请求方法，默认 POST */
  method?: 'POST' | 'GET'
  /** 请求体，会被 JSON 序列化 */
  body?: unknown
  /** 额外请求头，例如 Authorization */
  headers?: Record<string, string>
  /** 收到一个事件时回调，data 为 JSON.parse 后的结果（解析失败时为原始字符串） */
  onEvent: (event: string, data: unknown) => void
  /** 请求或读取失败时回调 */
  onError?: (error: Error) => void
  /** 流正常结束时回调 */
  onDone?: () => void
}

export interface SSEStreamController {
  abort: () => void
}

/** 解析单个 SSE 报文块 */
function parseBlock(block: string, onEvent: (event: string, data: unknown) => void): void {
  let eventName = 'message'
  const dataLines: string[] = []

  for (const rawLine of block.split('\n')) {
    const line = rawLine.replace(/\r$/, '')
    if (!line) continue
    // 以冒号开头的行是注释（常用于心跳），直接忽略
    if (line.startsWith(':')) continue
    if (line.startsWith('event:')) {
      eventName = line.slice('event:'.length).trim()
      continue
    }
    if (line.startsWith('data:')) {
      dataLines.push(line.slice('data:'.length).replace(/^\s/, ''))
    }
  }

  if (dataLines.length === 0) return

  const rawData = dataLines.join('\n')
  let payload: unknown = rawData
  try {
    payload = JSON.parse(rawData) as unknown
  } catch {
    payload = rawData
  }
  onEvent(eventName, payload)
}

/** 从缓冲区中切出所有完整报文，返回剩余未完成的部分 */
function drainBuffer(
  buffer: string,
  onEvent: (event: string, data: unknown) => void,
): string {
  let rest = buffer.replace(/\r\n/g, '\n')
  let index = rest.indexOf('\n\n')
  while (index !== -1) {
    const block = rest.slice(0, index)
    rest = rest.slice(index + 2)
    if (block.trim()) parseBlock(block, onEvent)
    index = rest.indexOf('\n\n')
  }
  return rest
}

/**
 * 建立 SSE 流式连接。
 * @returns 可调用 abort() 中断连接
 */
export function createSSEStream(options: SSEStreamOptions): SSEStreamController {
  const controller = new AbortController()
  let settled = false

  const run = async (): Promise<void> => {
    try {
      const response = await fetch(options.url, {
        method: options.method ?? 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'text/event-stream',
          ...(options.headers ?? {}),
        },
        body: options.body === undefined ? undefined : JSON.stringify(options.body),
        signal: controller.signal,
      })

      if (!response.ok) {
        throw new Error(`流式请求失败（HTTP ${response.status}）`)
      }
      if (!response.body) {
        throw new Error('当前浏览器不支持流式响应')
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      for (;;) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        buffer = drainBuffer(buffer, options.onEvent)
      }

      buffer += decoder.decode()
      if (buffer.trim()) {
        drainBuffer(`${buffer}\n\n`, options.onEvent)
      }

      if (!settled) {
        settled = true
        options.onDone?.()
      }
    } catch (error) {
      // 用户主动中断视为正常结束，不再上报错误
      if (controller.signal.aborted) {
        if (!settled) {
          settled = true
          options.onDone?.()
        }
        return
      }
      if (settled) return
      settled = true
      const err = error instanceof Error ? error : new Error('流式请求异常')
      options.onError?.(err)
    }
  }

  void run()

  return {
    abort: () => {
      controller.abort()
    },
  }
}
