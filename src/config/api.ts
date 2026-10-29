/** Operator configuration only. Browser users never enter an API URL or key. */
function configuredBaseUrl() {
  const value = import.meta.env.VITE_API_BASE_URL?.trim() || '/api'
  if (value === '/api') return value
  try {
    const url = new URL(value)
    if (!['https:', 'http:'].includes(url.protocol) || url.username || url.password) return '/api'
    url.hash = ''
    return url.toString().replace(/\/$/, '')
  } catch { return '/api' }
}
export const apiConfig = {
  defaultBaseUrl: configuredBaseUrl(), timeout: 20000,
  paths: {
    chat: 'chat', login: 'auth/login', register: 'auth/register', logout: 'auth/logout',
    me: 'auth/me', guest: 'auth/guest', conversations: 'conversations', feedback: 'feedback',
  },
}
// ASVS 13.2.4: never restore a user-entered endpoint from browser storage.
export function getApiBaseUrl() { return apiConfig.defaultBaseUrl }
