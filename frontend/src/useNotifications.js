import { useCallback, useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { getNotifications, markAllNotifications, markNotification, undoMarkAll } from './api.js'
import { showToast, showUndo } from './toast.js'
import { useApi } from './useApi.js'
import { useReloadOnReturn } from './useReloadOnReturn.js'

const PAGE_SIZE = 20
const MAX_SHOWN = 500

export function useNotifications() {
  const [limit, setLimit] = useState(PAGE_SIZE)
  const load = useCallback(() => getNotifications(limit), [limit])
  const { data, error, reload } = useApi(load)
  const { pathname } = useLocation()

  useReloadOnReturn(reload)
  useEffect(() => reload(), [pathname, reload])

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

  const searchOlder = useCallback(
    () => setLimit((current) => Math.min(MAX_SHOWN, current * 2)),
    [],
  )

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
      // A second click finds nothing left, and must not replace the undo of the first one.
      if (marked.count === 0) return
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
    loadingMore: Boolean(data?.has_more) && data.notifications.length < limit && !error,
    showMore: () => setLimit((current) => current + PAGE_SIZE),
    searchOlder,
  }
}
