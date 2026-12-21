import { useEffect, useState } from 'react'
import { formatAgo } from '../format.js'

const UPDATE_MS = 30 * 1000

function TimeAgo({ value }) {
  const [, setTick] = useState(0)

  useEffect(() => {
    const timer = setInterval(() => setTick((tick) => tick + 1), UPDATE_MS)
    return () => clearInterval(timer)
  }, [])

  return <time dateTime={value}>{formatAgo(value)}</time>
}

export default TimeAgo
