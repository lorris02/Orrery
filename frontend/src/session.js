import { useSyncExternalStore } from 'react'

// Only a hint for which page to show first. The login itself is a cookie no script can read.
const STORAGE_KEY = 'has-session'
const listeners = new Set()
let hasSession = read()

function read() {
  try {
    return localStorage.getItem(STORAGE_KEY) !== null
  } catch {
    return false
  }
}

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function setSession(active) {
  if (active === hasSession) return
  hasSession = active
  try {
    if (active) localStorage.setItem(STORAGE_KEY, '1')
    else localStorage.removeItem(STORAGE_KEY)
  } catch {
    // Without storage the landing page shows first, until the server has answered.
  }
  listeners.forEach((listener) => listener())
}

export const getSession = () => hasSession
export const useSession = () => useSyncExternalStore(subscribe, () => hasSession)
