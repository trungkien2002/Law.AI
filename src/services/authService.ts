import type { LoginPayload, RegisterPayload } from '@/types/auth'
import { apiConfig } from '@/config/api'
import { adaptLoginPayload } from '@/services/adapters'
import { request } from '@/services/apiClient'
import { readGuestToken } from '@/services/tokenState'

export async function login(payload: LoginPayload) {
  return adaptLoginPayload(await request(apiConfig.paths.login, {
    method: 'POST', data: { username: payload.username, password: payload.password, guest_token: readGuestToken() },
  }))
}
export async function register(payload: RegisterPayload) {
  return adaptLoginPayload(await request(apiConfig.paths.register, {
    method: 'POST', data: { ...payload, guest_token: readGuestToken() },
  }))
}
export function guest() { return request(apiConfig.paths.guest, { method: 'POST', data: {} }) }
export function logout() { return request(apiConfig.paths.logout, { method: 'POST' }) }
export function me() { return request(apiConfig.paths.me, { timeout: 10000 }) }
export async function changePassword(currentPassword: string, newPassword: string) {
  return adaptLoginPayload(await request('auth/password', {
    method: 'POST', data: { current_password: currentPassword, new_password: newPassword },
  }))
}
