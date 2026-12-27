import { useRef, useState } from 'react'
import { flushSync } from 'react-dom'

export function useConfirming() {
  const section = useRef(null)
  const [confirming, setConfirming] = useState(false)

  function change(next) {
    flushSync(() => setConfirming(next))
    const field = section.current.querySelector('input:not([hidden])')
    // The last button is the safe one, so a key held down can't confirm.
    const button = [...section.current.querySelectorAll('button')].at(-1)
    const target = field ?? button
    target.focus()
  }

  return { section, confirming, ask: () => change(true), cancel: () => change(false) }
}
