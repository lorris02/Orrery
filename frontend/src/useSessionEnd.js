import { useLayoutEffect } from 'react'
import { useNavigate } from 'react-router'
import { setSessionEndHandler } from './api.js'
import { getSession } from './session.js'

export function useSessionEnd() {
  const navigate = useNavigate()

  // Set before the requests of this page are sent.
  useLayoutEffect(() => {
    setSessionEndHandler(() => {
      const { pathname, search } = window.location
      // Several requests can fail at once, and only the first one still sees the real page.
      if (pathname === '/login') return
      const notice = getSession()
        ? 'You’ve been logged out. Log in to continue.'
        : 'Log in to continue.'
      navigate('/login', { replace: true, state: { from: pathname + search, notice } })
    })
    return () => setSessionEndHandler(null)
  }, [navigate])
}
