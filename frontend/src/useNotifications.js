import { useCallback, useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { getNotifications, markNotification } from './api.js'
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
      showToast(`Not marked as ${state}. The server didn’t respond.`, () => markRead(id, read))
    }
  }

  return {
    data,
    error,
    reload,
    markRead,
    canShowMore: Boolean(data?.has_more) && limit < MAX_SHOWN,
    showMore: () => setLimit((current) => current + PAGE_SIZE),
  }
}
