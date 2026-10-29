import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { LoginPayload, RegisterPayload, User } from '@/types/auth'
import * as authService from '@/services/authService'
import { adaptUserPayload } from '@/services/adapters'
import { ApiError, isApiError } from '@/services/apiError'
import { isRecord } from '@/utils/guard'
import { clearGuestToken, clearStoredToken, getMemoryToken, markSession, readGuestToken, readStoredToken, setMemoryToken, writeGuestToken, writeStoredToken } from '@/services/tokenState'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const guestId = ref<string | null>(null)
  const initialized = ref(false)
  const loading = ref(false)
  const error = ref('')
  let restoreTask: Promise<void> | null = null
  const isAuthenticated = computed(() => user.value !== null)
  const sessionId = computed(() => user.value?.id ?? guestId.value)
  const hasSession = computed(() => sessionId.value !== null)

  function clearSession() {
    const previousToken = getMemoryToken()
    user.value = null
    guestId.value = null
    markSession(false)
    clearStoredToken(previousToken ?? undefined)
    restoreTask = null
  }
  function applySession(nextUser: User, token: string | undefined, remember: boolean) {
    if (!token) throw new ApiError('invalid_response', 'Không khởi tạo được phiên. Bạn thử lại nhé.')
    writeStoredToken(token, remember)
    clearGuestToken()
    guestId.value = null
    user.value = nextUser
    markSession(true)
    error.value = ''
  }
  async function restoreSession() {
    error.value = ''
    try {
      for (const [kind, token] of [['account', readStoredToken()], ['guest', readGuestToken()]] as const) {
        if (!token) continue
        setMemoryToken(token)
        try {
          const data = await authService.me()
          if (isRecord(data) && typeof data.guest_id === 'string' && data.user === null) {
            guestId.value = data.guest_id
            user.value = null
          } else {
            user.value = adaptUserPayload(data)
            guestId.value = null
          }
          markSession(true)
          return
        } catch (caught) {
          if (!isApiError(caught) || caught.status !== 401) throw caught
          if (kind === 'account') clearStoredToken(token)
          else clearGuestToken()
        }
      }
      const data = await authService.guest()
      if (!isRecord(data) || typeof data.guest_id !== 'string' || typeof data.access_token !== 'string') {
        throw new ApiError('invalid_response', 'Chưa tạo được phiên trò chuyện. Bạn thử lại nhé.')
      }
      writeGuestToken(data.access_token)
      guestId.value = data.guest_id
      user.value = null
      markSession(true)
    } catch (caught) {
      error.value = isApiError(caught) ? caught.message : 'Chưa kết nối được dịch vụ trò chuyện.'
      setMemoryToken(null)
      user.value = null
      guestId.value = null
    } finally { initialized.value = true }
  }
  function restore(force = false) {
    if (force || !restoreTask) {
      restoreTask = (async () => {
        if (navigator.locks) await navigator.locks.request('lawai-session', restoreSession)
        else await restoreSession()
      })()
    }
    return restoreTask
  }
  async function login(payload: LoginPayload) {
    loading.value = true
    error.value = ''
    try {
      const session = await authService.login(payload)
      applySession(session.user, session.accessToken, payload.remember === true)
      return true
    } catch (caught) {
      error.value = isApiError(caught) ? caught.message : 'Không đăng nhập được.'
      return false
    } finally { loading.value = false }
  }
  async function register(payload: RegisterPayload) {
    loading.value = true
    error.value = ''
    try {
      const session = await authService.register(payload)
      applySession(session.user, session.accessToken, true)
      return true
    } catch (caught) {
      error.value = isApiError(caught) ? caught.message : 'Không tạo được tài khoản.'
      return false
    } finally { loading.value = false }
  }
  async function logout() {
    let confirmed = true
    try { await authService.logout() } catch { confirmed = false }
    clearSession()
    await restore(true)
    return confirmed
  }
  async function changePassword(currentPassword: string, newPassword: string) {
    const session = await authService.changePassword(currentPassword, newPassword)
    applySession(session.user, session.accessToken, false)
  }
  return { user, guestId, sessionId, hasSession, initialized, loading, error, isAuthenticated,
    restore, login, register, logout, changePassword, clearSession }
})
