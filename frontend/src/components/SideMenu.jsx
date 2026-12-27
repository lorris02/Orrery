import { useEffect, useRef, useState } from 'react'
import { Menu, X } from 'lucide-react'
import { NavLink } from 'react-router'
import { PAGES } from '../places.js'

function SideMenu({ unread }) {
  const [open, setOpen] = useState(false)
  const box = useRef(null)
  const button = useRef(null)
  const count = unread > 99 ? '99+' : unread

  useEffect(() => {
    if (!open) return undefined
    const closeOutside = (event) => {
      if (!box.current.contains(event.target)) setOpen(false)
    }
    document.addEventListener('pointerdown', closeOutside)
    document.addEventListener('focusin', closeOutside)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('focusin', closeOutside)
    }
  }, [open])

  function close() {
    setOpen(false)
    button.current.focus()
  }

  function handleKey(event) {
    if (event.key !== 'Escape' || !open) return
    // The page behind also listens for Escape, for example to close the selected day.
    event.stopPropagation()
    close()
  }

  return (
    <div className="side-menu" role="presentation" ref={box} onKeyDown={handleKey}>
      <button
        className="popover__button side-menu__button"
        type="button"
        ref={button}
        aria-label={unread > 0 ? `Menu, ${count} unread` : 'Menu'}
        aria-expanded={open}
        aria-controls="side-menu"
        onClick={() => setOpen(!open)}
      >
        {open ? <X size={20} /> : <Menu size={20} />}
        {unread > 0 && !open && <span className="side-menu__dot" />}
      </button>
      <nav className="side-menu__panel" id="side-menu" aria-label="Main" hidden={!open}>
        {PAGES.map((page) => (
          <NavLink
            className="nav-link"
            key={page.path}
            to={page.path}
            onClick={close}
          >
            <page.Icon size={18} />
            {page.label}
            {page.path === '/' && unread > 0 && (
              <span className="nav-link__count">
                {count}
                <span className="visually-hidden"> unread</span>
              </span>
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}

export default SideMenu
