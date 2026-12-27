import { useEffect } from 'react'

const REFRESH_MS = 15 * 60 * 1000

export function useReloadOnReturn(reload) {
  useEffect(() => {
    const reloadIfVisible = () => {
      if (!document.hidden) reload()
    }
    const timer = setInterval(reloadIfVisible, REFRESH_MS)
    document.addEventListener('visibilitychange', reloadIfVisible)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', reloadIfVisible)
    }
  }, [reload])
}
