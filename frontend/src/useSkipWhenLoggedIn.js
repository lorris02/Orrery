import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { getCurrentUser } from './api.js'
import { setSession } from './session.js'

export function useSkipWhenLoggedIn(to = '/') {
  const navigate = useNavigate()

  useEffect(() => {
    let active = true
    getCurrentUser()
      .then((response) => {
        if (!active) return
        setSession(response.ok)
        if (response.ok) navigate(to, { replace: true })
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [navigate, to])
}
