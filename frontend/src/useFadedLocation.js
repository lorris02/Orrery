import { useEffect, useState } from 'react'
import { flushSync } from 'react-dom'
import { useLocation } from 'react-router'
import { isStill } from './motion.js'

export function useFadedLocation() {
  const location = useLocation()
  const [shown, setShown] = useState(location)
  const samePage = location.pathname === shown.pathname

  useEffect(() => {
    if (samePage) return
    const show = () => flushSync(() => setShown(location))
    if (!document.startViewTransition || isStill()) {
      queueMicrotask(show)
      return
    }
    // A second click during the fade skips the first one, which rejects its promise.
    document.startViewTransition(show).ready.catch(() => {})
  }, [location, samePage])

  return samePage ? location : shown
}
