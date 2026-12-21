import { useEffect, useState } from 'react'
import { Check, LoaderCircle } from 'lucide-react'

const DONE_MS = 1500

function BusyButton({ busy, failed, className = 'button', children, ...props }) {
  const [wasBusy, setWasBusy] = useState(busy)
  const [done, setDone] = useState(false)

  if (wasBusy !== busy) {
    setWasBusy(busy)
    setDone(wasBusy && !failed)
  }

  useEffect(() => {
    if (!done) return undefined
    const timer = setTimeout(() => setDone(false), DONE_MS)
    return () => clearTimeout(timer)
  }, [done])

  return (
    <button className={`${className} button--busy`} disabled={busy} {...props}>
      {busy && <LoaderCircle className="button__spinner" size={18} />}
      {done && <Check className="button__tick" size={18} />}
      {children}
    </button>
  )
}

export default BusyButton
