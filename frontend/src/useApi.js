import { useCallback, useEffect, useState } from 'react'

export const GENERAL_ERROR = 'Something went wrong. Please try again.'

export function useApi(load) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0)
  const reload = useCallback(() => setVersion((current) => current + 1), [])

  useEffect(() => {
    let active = true

    async function run() {
      try {
        const response = await load()
        const body = response.ok ? await response.json() : null
        if (!active) return
        if (body) setData(body)
        setError(body ? '' : [404, 422].includes(response.status) ? 'missing' : 'failed')
      } catch {
        if (active) setError('failed')
      }
    }

    run()
    return () => {
      active = false
    }
  }, [load, version])

  const retry = () => {
    setError('')
    reload()
  }

  return { data, error, reload, retry }
}
