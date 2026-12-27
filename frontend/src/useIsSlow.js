import { useEffect, useState } from 'react'

const SLOW_MS = 8000

export function useIsSlow(waiting) {
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    if (!waiting) return undefined
    const timer = setTimeout(() => setSlow(true), SLOW_MS)
    return () => {
      clearTimeout(timer)
      setSlow(false)
    }
  }, [waiting])

  return slow
}
