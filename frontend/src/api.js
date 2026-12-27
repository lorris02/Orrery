export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8001'

const RETRY_FOR_MS = 90 * 1000
const FIRST_PAUSE_MS = 1000
const LONGEST_PAUSE_MS = 10 * 1000
// Shorter than the 15 quiet minutes after which the API goes to sleep.
const AWAKE_FOR_MS = 10 * 60 * 1000

let answeredAt = -Infinity
let onSessionEnd = null

export function setSessionEndHandler(handler) {
  onSessionEnd = handler
}

async function send(path, method = 'GET', body = undefined, timeout = RETRY_FOR_MS) {
  const response = await fetch(`${API_URL}${path}`, {
    method,
    credentials: 'include',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body && JSON.stringify(body),
    signal: AbortSignal.timeout(timeout),
  })
  answeredAt = Date.now()
  if (response.status === 401 && onSessionEnd) {
    onSessionEnd()
    // The page is about to be replaced, so no caller gets an answer to show an error for.
    return new Promise(() => {})
  }
  return response
}

async function sendUntilAnswered(path) {
  const end = Date.now() + RETRY_FOR_MS
  let pause = FIRST_PAUSE_MS
  for (;;) {
    try {
      return await send(path, 'GET', undefined, end - Date.now())
    } catch (error) {
      if (Date.now() + pause >= end) throw error
    }
    await new Promise((resolve) => setTimeout(resolve, pause))
    pause = Math.min(pause * 2, LONGEST_PAUSE_MS)
  }
}

async function request(path, method = 'GET', body = undefined) {
  if (method === 'GET') return sendUntilAnswered(path)
  // A change is sent only once, because the first one may have worked even if its answer got lost.
  if (Date.now() - answeredAt > AWAKE_FOR_MS) await sendUntilAnswered('/health')
  return send(path, method, body)
}

export const warmUp = () => send('/health').catch(() => {})
export const getHealth = () => request('/health')
export const getJobsHealth = () => request('/health/jobs')
export const signUp = (email, password) => request('/auth/signup', 'POST', { email, password })
export const verifyEmail = (email, code) => request('/auth/verify-email', 'POST', { email, code })
export const resendCode = (email) => request('/auth/resend-code', 'POST', { email })
export const logIn = (email, password) => request('/auth/login', 'POST', { email, password })
export const logOut = () => request('/auth/logout', 'POST')
export const getCurrentUser = () => request('/auth/me')
export const requestPasswordReset = (email) => request('/auth/password-reset', 'POST', { email })
export const resetPassword = (email, code, password) =>
  request('/auth/password-reset/confirm', 'POST', { email, code, password })
export const getGithubConnection = () => request('/github')
export const getRepos = () => request('/repos')
export const getRepo = (id) => request(`/repos/${encodeURIComponent(id)}`)
export const startRefresh = () => request('/repos/import', 'POST')
// Asked every 2 seconds anyway, so a failed one isn't repeated.
export const getRefresh = () => send('/repos/import')
export const getSaved = () => request('/github/saved')
export const getOfferedMove = () => request('/github/move')
export const moveGithub = () => request('/github/move', 'POST')
export const disconnectGithub = () => request('/github', 'DELETE')
export const getNotifications = (limit) => request(`/notifications?limit=${limit}`)
export const markAllNotifications = () => request('/notifications/read-all', 'POST')
export const undoMarkAll = (marked) => request('/notifications/unread-all', 'POST', marked)
export const markNotification = (id, read) => request(`/notifications/${id}`, 'PATCH', { read })
export const getAlertSettings = () => request('/settings/notifications')
export const updateAlertSettings = (changes) =>
  request('/settings/notifications', 'PATCH', changes)
export const updateAppearance = (changes) => request('/settings/appearance', 'PATCH', changes)
export const getDashboard = () => request('/dashboard/summary')
export const getDayTraffic = (day) => request(`/dashboard/traffic/${day}`)
export const getFollowerHistory = () => request('/followers/history')
export const getStarHistory = (id) => request(`/repos/${encodeURIComponent(id)}/stars/history`)
export const getRepoTraffic = (id, from) =>
  request(`/repos/${encodeURIComponent(id)}/traffic?from=${from}`)
export const requestEmailChange = (email, password) =>
  request('/account/email', 'POST', { email, password })
export const confirmEmailChange = (code) => request('/account/email/confirm', 'POST', { code })
export const changePassword = (currentPassword, newPassword) =>
  request('/account/password', 'POST', {
    current_password: currentPassword,
    new_password: newPassword,
  })
export const deleteAccount = (password) => request('/account', 'DELETE', { password })
