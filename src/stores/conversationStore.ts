import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import type { ChatMessage, Conversation, FeedbackRating } from '@/types/chat'
import { ApiError, isApiError } from '@/services/apiError'
import { sendChat, waitForChat } from '@/services/chatService'
import {
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  renameConversation,
} from '@/services/conversationService'
import { sendFeedback } from '@/services/feedbackService'
import { useAuthStore } from '@/stores/authStore'
import { useToastStore } from '@/stores/toastStore'
import { groupConversations } from '@/utils/datetime'
import { createId, ownerStorageId } from '@/utils/id'
import { fold, titleFromMessage } from '@/utils/text'

const NEW_DRAFT = '__new__'

function draftKey(id: string | null) {
  return id ?? NEW_DRAFT
}

function blankConversation(): Conversation {
  const now = new Date().toISOString()
  return {
    id: createId(),
    title: 'Cuộc trò chuyện mới',
    createdAt: now,
    updatedAt: now,
    titleEdited: false,
    messagesLoaded: true,
    remoteCreated: false,
    messages: [],
  }
}

export const useConversationStore = defineStore('conversation', () => {
  const auth = useAuthStore()
  const ownerId = computed(() => ownerStorageId(auth.sessionId))
  const conversations = ref<Conversation[]>([])
  const activeId = ref<string | null>(null)
  const drafts = ref<Record<string, string>>({})
  const search = ref('')
  const pending = ref(false)
  const loading = ref(false)
  const ready = ref(false)
  const loadError = ref('')
  const loadedOwner = ref('')
  const liveStatus = ref('')
  const hydratingIds = ref<Record<string, boolean>>({})
  const hydrateErrors = ref<Record<string, string>>({})
  let abortController: AbortController | null = null
  let inflight: { owner: string, task: Promise<void> } | null = null
  const resumed = new Set<string>()
  const monitors = new Map<string, AbortController>()

  const activeConversation = computed(() => conversations.value.find((item) => item.id === activeId.value) ?? null)
  const activeBusy = computed(() => pending.value || !!activeConversation.value?.messages.some((m) => m.status === 'processing'))
  const draft = computed(() => drafts.value[draftKey(activeId.value)] ?? '')
  const filteredConversations = computed(() => {
    const query = fold(search.value.trim())
    const sorted = [...conversations.value].sort((a, b) => (b.updatedAt || '').localeCompare(a.updatedAt || ''))
    if (!query) return sorted
    return sorted.filter((conversation) => {
      if (fold(conversation.title).includes(query)) return true
      return conversation.messages.some((message) => fold(message.content).includes(query))
    })
  })
  const groupedConversations = computed(() => groupConversations(filteredConversations.value))
  function findMessage(messageId: string) {
    for (const conversation of conversations.value) {
      const message = conversation.messages.find((item) => item.id === messageId)
      if (message) return { conversation, message }
    }
    return null
  }

  function byId(id: string) {
    return conversations.value.find((item) => item.id === id) ?? null
  }

  function setDraft(value: string) {
    drafts.value[draftKey(activeId.value)] = value
  }

  function setSearch(value: string) {
    search.value = value
  }

  function adoptId(conversation: Conversation, nextId?: string) {
    if (!nextId || nextId === conversation.id) return
    const previousId = conversation.id
    conversation.id = nextId
    if (activeId.value === previousId) activeId.value = nextId
    const existing = drafts.value[previousId]
    if (existing) {
      drafts.value[nextId] = existing
      delete drafts.value[previousId]
    }
  }

  async function ensureRemote(conversation: Conversation) {
    if (conversation.remoteCreated) return
    const created = await createConversation(conversation.title)
    conversation.remoteCreated = true
    adoptId(conversation, created.id)
  }

  async function resolveAssistant(conversation: Conversation, assistant: ChatMessage, content: string, ownerAtStart: string) {
    pending.value = true
    liveStatus.value = 'Đã gửi câu hỏi. Đang chờ máy chủ xử lý.'
    const controller = new AbortController()
    abortController = controller
    let ok = false
    try {
      await ensureRemote(conversation)
      const result = await sendChat({ conversation_id: conversation.id, message: content }, controller.signal, (progress) => {
        if (ownerId.value !== ownerAtStart) return
        assistant.id = progress.id
        assistant.createdAt = progress.createdAt
        assistant.processing = progress.processing
      })
      if (ownerId.value !== ownerAtStart) return false
      adoptId(conversation, result.conversationId)
      if (result.id && !conversation.messages.some((item) => item !== assistant && item.id === result.id)) {
        assistant.id = result.id
      }
      assistant.processing = undefined
      assistant.durationSeconds = result.durationSeconds
      assistant.answerScope = result.answerScope
      assistant.content = result.content
      assistant.sources = result.sources
      assistant.structured = result.structured
      assistant.createdAt = new Date().toISOString()
      if (result.content.trim()) {
        assistant.status = 'complete'
        assistant.errorMessage = undefined
        liveStatus.value = 'Đã có phản hồi.'
        ok = true
      } else {
        assistant.status = 'empty'
        assistant.errorMessage = 'Máy chủ trả về nội dung trống.'
        liveStatus.value = 'Máy chủ trả về nội dung trống.'
      }
      conversation.updatedAt = assistant.createdAt
      return ok
    } catch (error) {
      if (ownerId.value !== ownerAtStart) return false
      const apiError = isApiError(error) ? error : new ApiError('network', 'Đã xảy ra lỗi không xác định.')
      assistant.createdAt = new Date().toISOString()
      if (apiError.code === 'cancelled') {
        assistant.status = 'cancelled'
        assistant.errorMessage = 'Bạn đã dừng yêu cầu.'
      } else if (apiError.code === 'timeout') {
        assistant.status = 'timeout'
        assistant.errorMessage = apiError.message
      } else {
        assistant.status = 'error'
        assistant.errorMessage = apiError.message
      }
      liveStatus.value = assistant.errorMessage ?? 'Không nhận được phản hồi.'
      conversation.updatedAt = assistant.createdAt
      return false
    } finally {
      pending.value = false
      if (abortController === controller) abortController = null

    }
  }

  async function sendMessage() {
    const content = draft.value.trim()
    if (!content || activeBusy.value || loading.value) return { ok: false, conversationId: activeId.value }
    if (!auth.hasSession) {
      await auth.restore(true)
      if (!auth.hasSession) {
        useToastStore().error(auth.error || 'Chưa kết nối được dịch vụ trò chuyện. Bạn thử lại nhé.')
        return { ok: false, conversationId: activeId.value }
      }
    }
    const ownerAtStart = ownerId.value
    drafts.value[draftKey(activeId.value)] = ''
    let conversation = activeConversation.value
    if (!conversation) {
      const created = blankConversation()
      conversations.value.unshift(created)
      activeId.value = created.id
      conversation = conversations.value.find((item) => item.id === created.id) ?? created
    }
    if (!conversation.titleEdited && !conversation.messages.some((item) => item.role === 'user')) conversation.title = titleFromMessage(content)
    const now = new Date().toISOString()
    conversation.messages.push({
      id: createId(),
      role: 'user',
      content,
      createdAt: now,
      status: 'complete',
    })
    conversation.messages.push({
      id: createId(),
      role: 'assistant',
      content: '',
      createdAt: now,
      status: 'processing',
    })
    const assistant = conversation.messages.at(-1)
    if (!assistant) return { ok: false, conversationId: conversation.id }
    conversation.messagesLoaded = true
    conversation.updatedAt = now

    const ok = await resolveAssistant(conversation, assistant, content, ownerAtStart)
    if (!ok && ownerId.value === ownerAtStart && !(drafts.value[conversation.id] ?? '').trim()) {
      drafts.value[conversation.id] = content
    }
    return { ok, conversationId: conversation.id }
  }

  async function retry(messageId: string) {
    if (pending.value) return
    const located = findMessage(messageId)
    if (!located || located.message.role !== 'assistant') return
    const index = located.conversation.messages.findIndex((item) => item.id === messageId)
    let content = ''
    for (let cursor = index - 1; cursor >= 0; cursor -= 1) {
      const candidate = located.conversation.messages[cursor]
      if (candidate?.role === 'user') {
        content = candidate.content
        break
      }
    }
    if (!content.trim()) return
    const assistant = located.message
    assistant.status = 'processing'
    assistant.content = ''
    assistant.errorMessage = undefined
    assistant.sources = undefined
    assistant.structured = undefined
    assistant.feedback = undefined
    assistant.feedbackSynced = undefined
    await resolveAssistant(located.conversation, assistant, content, ownerId.value)
  }

  function stop() {
    abortController?.abort()
    for (const message of activeConversation.value?.messages ?? []) {
      if (message.status === 'processing') monitors.get(message.id)?.abort()
    }
  }

  async function rate(messageId: string, rating: FeedbackRating) {
    const located = findMessage(messageId)
    if (!located || located.message.role !== 'assistant' || located.message.status !== 'complete') return
    located.message.feedback = rating
    located.message.feedbackSynced = false

    try {
      await sendFeedback({
        conversation_id: located.conversation.id,
        message_id: located.message.id,
        rating,
      })
      located.message.feedbackSynced = true

    } catch {
      located.message.feedbackSynced = false
    }
  }

  function select(id: string | null) {
    activeId.value = id
    if (id) void hydrate(id)
  }

  async function hydrate(id: string) {
    const current = byId(id)
    if (!current || current.messagesLoaded || hydratingIds.value[id]) return
    hydratingIds.value[id] = true
    delete hydrateErrors.value[id]
    try {
      const full = await getConversation(id)
      const index = conversations.value.findIndex((item) => item.id === id)
      if (index === -1) return
      const existing = conversations.value[index]
      if (!existing) return
      conversations.value[index] = {
        ...full,
        title: existing.titleEdited ? existing.title : full.title || existing.title,
        titleEdited: existing.titleEdited,
        remoteCreated: true,
        messagesLoaded: true,
      }
      const owner = ownerId.value
      for (const message of full.messages.filter((m) => m.status === 'processing')) {
        if (resumed.has(message.id)) continue
        resumed.add(message.id)
        const monitor = new AbortController()
        monitors.set(message.id, monitor)
        void waitForChat(message.id, monitor.signal, (progress) => {
          if (ownerId.value !== owner) return
          const target = byId(id)?.messages.find((item) => item.id === message.id)
          if (target) target.processing = progress.processing
        }).then(async () => {
          if (ownerId.value !== owner) return
          const refreshed = await getConversation(id)
          const position = conversations.value.findIndex((item) => item.id === id)
          if (position >= 0 && ownerId.value === owner) conversations.value[position] = refreshed
        }).catch((error: unknown) => {
          if (ownerId.value !== owner) return
          const currentMessage = byId(id)?.messages.find((item) => item.id === message.id)
          if (currentMessage) {
            currentMessage.status = isApiError(error) && error.code === 'cancelled' ? 'cancelled' : 'error'
            currentMessage.errorMessage = isApiError(error) ? error.message : 'Không tải được câu trả lời.'
          }
        }).finally(() => { resumed.delete(message.id); monitors.delete(message.id) })
      }
    } catch (error) {
      hydrateErrors.value[id] = isApiError(error) ? error.message : 'Không tải được hội thoại.'
    } finally {
      delete hydratingIds.value[id]
    }
  }

  async function doReload(owner: string) {
    if (pending.value && ready.value && loadedOwner.value === owner) return
    loading.value = true
    loadError.value = ''
    if (!auth.hasSession) {
      conversations.value = []
      loadedOwner.value = owner
      ready.value = true
      loading.value = false
      return
    }
    try {
      const rows = await listConversations()
      if (ownerId.value !== owner) return
      conversations.value = rows
      loadedOwner.value = owner
      ready.value = true
    } catch (error) {
      if (ownerId.value !== owner) return
      conversations.value = []
      loadedOwner.value = owner
      ready.value = true
      loadError.value = isApiError(error) ? error.message : 'Không tải được lịch sử hội thoại.'
    } finally {
      if (ownerId.value === owner) loading.value = false
    }
  }

  function reload() {
    const owner = ownerId.value
    if (inflight?.owner === owner) return inflight.task
    const task = doReload(owner).finally(() => {
      if (inflight?.task === task) inflight = null
    })
    inflight = { owner, task }
    return task
  }

  async function ensureLoaded() {
    if (ready.value && loadedOwner.value === ownerId.value) return
    await reload()
    if (loadedOwner.value !== ownerId.value) await reload()
  }

  async function rename(id: string, title: string) {
    const conversation = byId(id)
    const next = title.trim().slice(0, 80)
    if (!conversation || !next) throw new ApiError('bad_request', 'Tên hội thoại không được để trống.', 400)
    const previous = conversation.title
    conversation.title = next
    conversation.titleEdited = true
    conversation.updatedAt = new Date().toISOString()

    try {
      await renameConversation(id, next)
    } catch (error) {
      conversation.title = previous

      throw error
    }
  }

  async function remove(id: string) {
    try { await deleteConversation(id) } catch (error) {
      if (!(isApiError(error) && error.status === 404)) throw error
    }
    conversations.value = conversations.value.filter((item) => item.id !== id)
    if (activeId.value === id) activeId.value = null
    delete drafts.value[id]
  }

  function isHydrating(id: string) {
    return Boolean(hydratingIds.value[id])
  }

  function hydrateError(id: string) {
    return hydrateErrors.value[id] ?? ''
  }

  watch(ownerId, (next, previous) => {
    if (previous === undefined || next === previous) return
    ready.value = false
    abortController?.abort()
    for (const controller of monitors.values()) controller.abort()
    activeId.value = null
    conversations.value = []
    loadError.value = ''
    void reload()
  })

  return {
    conversations,
    activeId,
    activeConversation,
    activeBusy,
    draft,
    search,
    pending,
    loading,
    ready,
    loadError,
    loadedOwner,
    liveStatus,
    groupedConversations,
    setDraft,
    setSearch,
    sendMessage,
    retry,
    stop,
    rate,
    select,
    hydrate,
    ensureLoaded,
    reload,
    rename,
    remove,
    isHydrating,
    hydrateError,
    byId,
  }
})
