import { useEffect, useState } from 'react'
import { isStill } from './motion.js'

const COUNT_MS = 240

export function useCountUp(value) {
  const [progress, setProgress] = useState(() => (isStill() ? 1 : 0))

  useEffect(() => {
    if (isStill()) return undefined
    let frame
    let start
    function step(now) {
      start ??= now
      const passed = Math.min(1, (now - start) / COUNT_MS)
      setProgress(1 - (1 - passed) ** 3)
      if (passed < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
    return () => cancelAnimationFrame(frame)
  }, [])

  return Math.round(value * progress)
}
