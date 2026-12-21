export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8001'

export function signUp(email, password) {
  return fetch(`${API_URL}/auth/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
}
