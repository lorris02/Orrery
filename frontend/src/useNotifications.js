import { useCallback, useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { getNotifications, markNotificationRead } from './api.js'
import { SERVER_ERROR, useApi } from './useApi.js'

const PAGE_SIZE = 20
const MAX_SHOWN = 500
const REFRESH_MS = 15 * 60 * 1000

export function useNotifications() {
  const [limit, setLimit] = useState(PAGE_SIZE)
  const load = useCallback(() => getNotifications(limit), [limit])
  const { data, error, reload } = useApi(load)
  const [readError, setReadError] = useState('')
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

  async function markRead(id) {
    setReadError('')
    try {
      const response = await markNotificationRead(id)
      if (!response.ok) setReadError(SERVER_ERROR)
      reload()
    } catch {
      setReadError(SERVER_ERROR)
    }
  }

  return {
    data,
    error,
    reload,
    readError,
    markRead,
    canShowMore: Boolean(data?.has_more) && limit < MAX_SHOWN,
    showMore: () => setLimit((current) => current + PAGE_SIZE),
  }
}
