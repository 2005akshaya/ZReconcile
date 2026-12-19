import axios from 'axios'

let key = ''
export let identity = null
export const socketKey = () => key

export async function signIn(value) {
  const { data } = await api.get('/me', { headers: { Authorization: 'Bearer ' + value } })
  if (!data.actor || !data.role) throw new Error('Invalid response')
  key = value
  identity = data
  api.defaults.headers.common.Authorization = 'Bearer ' + value
  return data
}

export async function employeeLogin(credentials) {
  const {data} = await api.post('/auth/login', credentials)
  const {token, ...user} = data
  key = token
  identity = user
  api.defaults.headers.common.Authorization = 'Bearer ' + token
  return user
}

// One entry point for the login screen. Employee accounts authenticate with
// email/password; workspace admins and reviewers authenticate with an access
// key. The server response still decides the user's role and therefore which
// pages they can access.
export async function unifiedLogin({ email, credential }) {
  const value = credential.trim()
  if (!value) throw new Error('Enter your password or access key.')

  if (email.trim()) {
    let employeeError
    try {
      return await employeeLogin({ email: email.trim(), password: value })
    } catch (error) {
      // Only fall back for invalid employee credentials. Network failures,
      // rate limits, and server errors should be shown instead of retried.
      if (![400, 401, 422].includes(error.response?.status)) throw error
      employeeError = error
    }
    try {
      return await signIn(value)
    } catch (accessError) {
      // Keep the useful employee error when the same credential is not also
      // an administrator/reviewer access key.
      throw employeeError || accessError
    }
  }
  return signIn(value)
}

export async function updateAccessKey(value) {
  const accessKey = value.trim()
  await api.post('/auth/access-key', { access_key: accessKey })
  key = accessKey
  api.defaults.headers.common.Authorization = 'Bearer ' + accessKey
}

export async function signOut() {
  if (identity?.name) {
    try { await api.post('/auth/logout') } catch { /* Clear local state even if offline. */ }
  }
  key = ''
  identity = null
  delete api.defaults.headers.common.Authorization
  window.location.reload()
}

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api', timeout: 8000, headers: { 'Content-Type': 'application/json' } })
export async function getOrFallback(path, fallback) {
  try { const { data } = await api.get(path); return { data, live: true } } catch { return { data: fallback, live: false } }
}
export const endpoints = { dashboard: '/dashboard', transactions: '/transactions', invoices: '/invoices', imports: '/imports', matches: '/matches', anomalies: '/anomalies', approvals: '/approvals', rules: '/rules', automation: '/automation', reports: '/reports', audit: '/audit-logs', copilot: '/copilot', risk: '/risk' }

export async function streamCopilot(question, onEvent) {
  const response = await fetch(`${api.defaults.baseURL}/copilot/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(api.defaults.headers.common.Authorization ? { Authorization: api.defaults.headers.common.Authorization } : {}) },
    body: JSON.stringify({ question })
  })
  if (!response.ok) throw new Error(`Copilot request failed (${response.status})`)
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    buffer += decoder.decode(value || new Uint8Array(), { stream: !done })
    const events = buffer.split('\n\n')
    buffer = events.pop() || ''
    for (const event of events) {
      const line = event.split('\n').find(item => item.startsWith('data: '))
      if (line) onEvent(JSON.parse(line.slice(6)))
    }
    if (done) break
  }
}

export async function uploadImport(file, category) {
  const body = new FormData()
  body.append('file', file)
  const { data } = await api.post(`${endpoints.imports}?category=${encodeURIComponent(category)}`, body, { headers: { 'Content-Type': 'multipart/form-data' } })
  return data
}
export function errorMessage(error) {
  const status = error.response?.status
  if (!error.response && error.message && !error.request) return error.message
  if (status === 429) return 'Too many requests. Wait one minute before retrying.'
  if (status === 413) return 'File too large. Choose a smaller file.'
  if (status === 403) return 'Your role does not allow this action.'
  const detail = error.response?.data?.detail
  if (Array.isArray(detail)) return detail.map(item => item.msg).join(' ')
  if (typeof detail === 'string' && status < 500) return detail
  if (error.code === 'ECONNABORTED') return 'Request timed out. Refresh before repeating a change.'
  return 'Service unavailable. Check your connection and refresh before retrying.'
}

