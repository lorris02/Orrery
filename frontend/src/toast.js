import { useSyncExternalStore } from 'react'

const listeners = new Set()
let toast = null
let count = 0

function set(next) {
  toast = next
  listeners.forEach((listener) => listener())
}

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function showToast(text, onRetry = null) {
  count += 1
  set({ id: count, text, onRetry })
}

export const hideToast = () => set(null)
export const useToast = () => useSyncExternalStore(subscribe, () => toast)
