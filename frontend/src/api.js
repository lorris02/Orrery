export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8001'

function request(path, method = 'GET', body = undefined) {
  return fetch(`${API_URL}${path}`, {
    method,
    credentials: 'include',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body && JSON.stringify(body),
  })
}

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
export const getRefresh = () => request('/repos/import')
export const disconnectGithub = () => request('/github', 'DELETE')
export const getNotifications = (limit) => request(`/notifications?limit=${limit}`)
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
