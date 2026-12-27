import { useEffect, useId, useRef, useState } from 'react'
import { useTooltip } from '../useTooltip.js'

const STEPS = { ArrowDown: 1, ArrowUp: -1 }

function Menu({ id, label, onClose, children }) {
  const menu = useRef(null)
  const getItems = () => [...menu.current.querySelectorAll('[role^="menuitem"]')]

  useEffect(() => {
    const checked = menu.current.querySelector('[aria-checked="true"]')
    const target = checked ?? menu.current.querySelector('[role^="menuitem"]')
    target.focus({ preventScroll: true })
  }, [])

  function handleClick(event) {
    const item = event.target.closest('[role^="menuitem"]')
    if (item && !('staysOpen' in item.dataset)) onClose()
  }

  function handleKey(event) {
    if (event.key === 'Escape') {
      // The page behind also listens for Escape, for example to close the selected day.
      event.stopPropagation()
      onClose()
      return
    }
    const items = getItems()
    const step = event.key === 'Tab' ? (event.shiftKey ? -1 : 1) : STEPS[event.key]
    const current = items.indexOf(document.activeElement)
    let next = null
    if (step) next = (current + step + items.length) % items.length
    if (event.key === 'Home') next = 0
    if (event.key === 'End') next = items.length - 1
    if (next === null) return
    event.preventDefault()
    items[next].focus()
  }

  return (
    <div
      className="popover__menu"
      id={id}
      role="menu"
      tabIndex={-1}
      aria-label={label}
      ref={menu}
      onClick={handleClick}
      onKeyDown={handleKey}
    >
      {children}
    </div>
  )
}

function Popover({ label, icon, side = 'below', header, footer, children }) {
  const [open, setOpen] = useState(false)
  const tooltip = useTooltip()
  const box = useRef(null)
  const button = useRef(null)
  const id = useId()

  useEffect(() => {
    if (!open) return undefined
    const closeOutside = (event) => {
      if (!box.current.contains(event.target)) setOpen(false)
    }
    document.addEventListener('pointerdown', closeOutside)
    // The focus also leaves when the search opens over it.
    document.addEventListener('focusin', closeOutside)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('focusin', closeOutside)
    }
  }, [open])

  function close() {
    setOpen(false)
    button.current.focus({ preventScroll: true })
    tooltip.close()
  }

  function toggle() {
    tooltip.close()
    setOpen(!open)
  }

  return (
    <div className={`popover popover--${side}`} ref={box}>
      <span className="tooltip-box" {...tooltip.handlers}>
        <button
          className="popover__button"
          type="button"
          ref={button}
          aria-label={label}
          aria-haspopup="menu"
          aria-expanded={open}
          aria-controls={open ? id : undefined}
          onClick={toggle}
        >
          {icon}
        </button>
        {tooltip.open && !open && (
          <span className={`tooltip tooltip--${side}`} aria-hidden="true">
            {label}
          </span>
        )}
      </span>
      {open && (
        <div className="popover__panel">
          {header}
          <Menu id={id} label={label} onClose={close}>
            {children}
          </Menu>
          {footer}
        </div>
      )}
    </div>
  )
}

export default Popover
