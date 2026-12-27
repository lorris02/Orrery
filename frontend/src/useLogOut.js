import { useNavigate } from 'react-router'
import { logOut } from './api.js'
import { setSession } from './session.js'

export function useLogOut() {
  const navigate = useNavigate()

  return async function leave(onError) {
    try {
      const response = await logOut()
      if (!response.ok) throw new Error('Not logged out')
      setSession(false)
      navigate('/login', { replace: true })
    } catch {
      onError()
    }
  }
}
