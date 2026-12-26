import { useCallback, useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { getNotifications, markAllNotifications, markNotification, undoMarkAll } from './api.js'
import { showToast, showUndo } from './toast.js'
import { useApi } from './useApi.js'

const PAGE_SIZE = 20
const MAX_SHOWN = 500
const REFRESH_MS = 15 * 60 * 1000

export function useNotifications() {
  const [limit, setLimit] = useState(PAGE_SIZE)
  const load = useCallback(() => getNotifications(limit), [limit])
  const { data, error, reload } = useApi(load)
  const { pathname } = useLocation()

  useEffect(() => {
    reload()
    const reloadIfVisible = () => {
      if (!document.hidden) reload()
    }
    const timer = setInterval(reloadIfVisible, REFRESH_MS)
    document.addEventListener('visibilitychange', reloadIfVisible)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', reloadIfVisible)
    }
  }, [pathname, reload])

  async function markRead(id, read = true) {
    try {
      const response = await markNotification(id, read)
      if (!response.ok) throw new Error('Not saved')
      reload()
      if (read) showUndo('Marked as read', () => markRead(id, false))
    } catch {
      const state = read ? 'read' : 'unread'
      showToast(`Not marked as ${state}. Please try again.`, () => markRead(id, read))
    }
  }

  async function undoAll(marked) {
    try {
      const response = await undoMarkAll(marked)
      if (!response.ok) throw new Error('Not saved')
      reload()
    } catch {
      showToast('Not marked as unread. Please try again.', () => undoAll(marked))
    }
  }

  async function markAllRead() {
    try {
      const response = await markAllNotifications()
      if (!response.ok) throw new Error('Not saved')
      const marked = await response.json()
      reload()
      showUndo('Marked all as read', () => undoAll(marked))
    } catch {
      showToast('Not marked as read. Please try again.', markAllRead)
    }
  }

  return {
    data,
    error,
    reload,
    markRead,
    markAllRead,
    canShowMore: Boolean(data?.has_more) && limit < MAX_SHOWN,
    showMore: () => setLimit((current) => current + PAGE_SIZE),
  }
}
