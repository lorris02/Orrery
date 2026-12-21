import { useSyncExternalStore } from 'react'

const MAX_SHOWN = 3
const listeners = new Set()
let toasts = []
let count = 0

function set(next) {
  toasts = next
  listeners.forEach((listener) => listener())
}

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

function add(toast) {
  count += 1
  const others = toasts.filter((item) => item.text !== toast.text)
  set([...others, { id: count, ...toast }].slice(-MAX_SHOWN))
}

export function showToast(text, onRetry = null) {
  add({ text, action: onRetry && 'Try again', onAction: onRetry, stays: onRetry !== null })
}

export const showUndo = (text, onUndo) => add({ text, action: 'Undo', onAction: onUndo })
export const showMilestone = (text) => add({ text, hasBurst: true })
export const hideToast = (id) => set(toasts.filter((toast) => toast.id !== id))
export const useToasts = () => useSyncExternalStore(subscribe, () => toasts)
