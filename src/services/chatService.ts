import { apiConfig } from '@/config/api'
import { adaptChatResponse, adaptHistoryMessage } from '@/services/adapters'
import { request } from '@/services/apiClient'
import { ApiError } from '@/services/apiError'
import { isRecord } from '@/utils/guard'
import { createId } from '@/utils/id'
import type { ChatRequest, ChatMessage } from '@/types/chat'

export async function sendChat(payload: ChatRequest, signal?: AbortSignal, onProgress?: (message: ChatMessage) => void) {
  const data = await request(apiConfig.paths.chat, {
    method: 'POST',
    data: {
      conversation_id: payload.conversation_id,
      message: payload.message,
      request_id: createId(),
    },
    signal,
  })
  return finishOrWait(data, signal, onProgress)
}

function pause(signal?: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    if (signal?.aborted) return reject(new ApiError('cancelled', 'Bạn đã dừng chờ. Máy chủ vẫn lưu câu trả lời.'))
    const abort = () => {
      window.clearTimeout(timer)
      reject(new ApiError('cancelled', 'Bạn đã dừng chờ. Máy chủ vẫn lưu câu trả lời.'))
    }
    const timer = window.setTimeout(() => {
      signal?.removeEventListener('abort', abort)
      resolve()
    }, 1200)
    signal?.addEventListener('abort', abort, { once: true })
  })
}

async function finishOrWait(data: unknown, signal?: AbortSignal, onProgress?: (message: ChatMessage) => void): Promise<ReturnType<typeof adaptChatResponse>> {
  let result = data
  const deadline = Date.now() + 45 * 60 * 1000
  while (isRecord(result) && isRecord(result.message)) {
    const message = result.message
    if (message.status === 'error') {
      throw new ApiError('server', typeof message.error_message === 'string' ? message.error_message : 'Không xử lý được câu hỏi.')
    }
    if (message.status !== 'processing') return adaptChatResponse(result)
    const progress = adaptHistoryMessage(message)
    if (progress) onProgress?.(progress)
    if (typeof message.id !== 'string') throw new ApiError('invalid_response', 'Thiếu mã câu trả lời.')
    if (Date.now() > deadline) throw new ApiError('timeout', 'Đã dừng chờ. Bạn có thể mở lại hội thoại để xem kết quả đã lưu.')
    await pause(signal)
    result = await request(`${apiConfig.paths.chat}/${encodeURIComponent(message.id)}`, { signal, timeout: 15000 })
  }
  throw new ApiError('invalid_response', 'Phản hồi máy chủ không đúng định dạng.')
}

export async function waitForChat(messageId: string, signal?: AbortSignal, onProgress?: (message: ChatMessage) => void) {
  return finishOrWait(await request(`${apiConfig.paths.chat}/${encodeURIComponent(messageId)}`, { signal }), signal, onProgress)
}
