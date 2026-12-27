import { useEffect } from 'react'
import { hasModifier, isInOverlay, isTyping } from './keys.js'

const STEPS = { j: 1, ArrowDown: 1, k: -1, ArrowUp: -1 }

export function useChangeKeys({ onStep, onMarkRead, arrowsIn, enabled = true }) {
  useEffect(() => {
    if (!enabled) return undefined
    function handleKey(event) {
      // Caps Lock turns the letters into capitals.
      const key = event.key.length === 1 ? event.key.toLowerCase() : event.key
      if (hasModifier(event) || isTyping(event) || isInOverlay(event)) return
      if (key === 'e') {
        onMarkRead()
        return
      }
      if (!(key in STEPS)) return
      // Elsewhere the arrow keys scroll the page.
      if (key.startsWith('Arrow') && !arrowsIn?.current?.contains(event.target)) return
      event.preventDefault()
      onStep(STEPS[key])
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  }, [enabled, onStep, onMarkRead, arrowsIn])
}
