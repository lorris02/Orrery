import { useEffect, useState } from 'react'
import { hideToast, useToasts } from '../toast.js'
import StarBurst from './StarBurst.jsx'

const SHOWN_MS = 6000

function Message({ toast, depth, held }) {
  const { id, text, action, onAction, stays, hasBurst } = toast
  const waits = stays || held

  useEffect(() => {
    if (waits) return undefined
    const timer = setTimeout(() => hideToast(id), SHOWN_MS)
    return () => clearTimeout(timer)
  }, [waits, id])

  function act() {
    hideToast(id)
    onAction()
  }

  return (
    <div className="toast" style={{ '--depth': depth }}>
      {hasBurst && <StarBurst />}
      <p className="toast__text">{text}</p>
      {action && (
        <button className="toast__button" type="button" onClick={act}>
          {action}
        </button>
      )}
      <button className="toast__button" type="button" onClick={() => hideToast(id)}>
        Dismiss
      </button>
      {!waits && <span className="toast__time" style={{ animationDuration: `${SHOWN_MS}ms` }} />}
    </div>
  )
}

function Toast() {
  const toasts = useToasts()
  const [held, setHeld] = useState(false)

  return (
    <div
      className="toasts"
      role="status"
      aria-atomic="false"
      onPointerEnter={() => setHeld(true)}
      onPointerLeave={() => setHeld(false)}
      onFocus={() => setHeld(true)}
      onBlur={() => setHeld(false)}
    >
      {toasts.map((toast, index) => (
        <Message
          key={toast.id}
          toast={toast}
          depth={toasts.length - 1 - index}
          held={held && toasts.length > 0}
        />
      ))}
    </div>
  )
}

export default Toast
