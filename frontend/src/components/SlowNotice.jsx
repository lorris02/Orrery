import { useEffect, useState } from 'react'

const SLOW_MS = 5000

function SlowMessage() {
  const [slow, setSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_MS)
    return () => clearTimeout(timer)
  }, [])

  return slow && <p className="notice">The server is starting. This can take a minute.</p>
}

function SlowNotice({ waiting }) {
  return <div role="status">{waiting && <SlowMessage />}</div>
}

export default SlowNotice
