import { useEffect, useRef, useState } from 'react'

function DrawIn({ children }) {
  const box = useRef(null)
  const [seen, setSeen] = useState(false)

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return
      setSeen(true)
      observer.disconnect()
    })
    observer.observe(box.current)
    return () => observer.disconnect()
  }, [])

  return (
    <div className={seen ? 'draw-in draw-in--seen' : 'draw-in'} ref={box}>
      {children}
    </div>
  )
}

export default DrawIn
