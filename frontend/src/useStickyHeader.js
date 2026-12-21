import { useEffect, useRef } from 'react'

const MIN_MOVE_PX = 8

export function useStickyHeader() {
  const header = useRef(null)

  useEffect(() => {
    const { dataset } = header.current
    let last = window.scrollY

    function update() {
      const longest = document.documentElement.scrollHeight - window.innerHeight
      // Safari scrolls past both ends for a moment, which would look like a change of direction.
      const now = Math.min(Math.max(window.scrollY, 0), Math.max(longest, 0))
      dataset.scrolled = now > 0
      if (now > 0 && Math.abs(now - last) < MIN_MOVE_PX) return
      dataset.hidden = now > last
      last = now
    }

    update()
    window.addEventListener('scroll', update, { passive: true })
    return () => window.removeEventListener('scroll', update)
  }, [])

  return header
}
