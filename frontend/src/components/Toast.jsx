import { useEffect, useState } from 'react'
import { hideToast, useToast } from '../toast.js'

const SHOWN_MS = 6000

function Message({ text, onRetry }) {
  const [held, setHeld] = useState(false)
  const stays = held || onRetry !== null

  useEffect(() => {
    if (stays) return undefined
    const timer = setTimeout(hideToast, SHOWN_MS)
    return () => clearTimeout(timer)
  }, [stays])

  function retry() {
    hideToast()
    onRetry()
  }

  return (
    <div
      className="toast"
      onPointerEnter={() => setHeld(true)}
      onPointerLeave={() => setHeld(false)}
      onFocus={() => setHeld(true)}
      onBlur={() => setHeld(false)}
    >
      <p className="toast__text">{text}</p>
      {onRetry && (
        <button className="toast__button" type="button" onClick={retry}>
          Try again
        </button>
      )}
      <button className="toast__button" type="button" onClick={hideToast}>
        Dismiss
      </button>
    </div>
  )
}

function Toast() {
  const toast = useToast()

  return (
    <div className="toasts" role="status">
      {toast && <Message key={toast.id} text={toast.text} onRetry={toast.onRetry} />}
    </div>
  )
}

export default Toast
