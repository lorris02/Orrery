import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router'

export const SERVER_ERROR = "Can't reach the server. Please try again."

export function useApi(load) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)
  const navigate = useNavigate()
  const reload = useCallback(() => setVersion((current) => current + 1), [])

  useEffect(() => {
    let active = true

    async function run() {
      try {
        const response = await load()
        const body = response.ok ? await response.json() : null
        if (!active) return
        if (response.status === 401) {
          navigate('/login', { replace: true })
          return
        }
        if (body) setData(body)
        setError(body ? '' : response.status === 404 ? 'Not found.' : SERVER_ERROR)
      } catch {
        if (active) setError(SERVER_ERROR)
      }
    }

    run()
    return () => {
      active = false
    }
  }, [load, navigate, version])

  return { data, error, reload }
}
