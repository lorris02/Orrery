import { useEffect, useState } from 'react'

export function useTooltip() {
  const [open, setOpen] = useState(false)
  const close = () => setOpen(false)

  useEffect(() => {
    if (!open) return undefined
    const closeOnEscape = (event) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('keydown', closeOnEscape)
    return () => document.removeEventListener('keydown', closeOnEscape)
  }, [open])

  return {
    open,
    close,
    handlers: {
      onPointerEnter: (event) => event.pointerType === 'mouse' && setOpen(true),
      onPointerLeave: close,
      onFocus: (event) => event.target.matches(':focus-visible') && setOpen(true),
      onBlur: close,
    },
  }
}
