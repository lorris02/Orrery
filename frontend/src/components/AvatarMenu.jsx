import { useEffect, useRef, useState } from 'react'
import { LogOut, Settings, User } from 'lucide-react'
import { Link, useNavigate } from 'react-router'
import { logOut } from '../api.js'
import { SERVER_ERROR } from '../useApi.js'
import Avatar from './Avatar.jsx'

function AvatarMenu({ connection, user }) {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const box = useRef(null)
  const button = useRef(null)
  const navigate = useNavigate()
  const close = () => setOpen(false)
  const username = connection?.username
  const name = connection?.name ?? username ?? user?.email ?? 'Your account'

  useEffect(() => {
    if (!open) return undefined
    const closeOutside = (event) => {
      if (!box.current.contains(event.target)) setOpen(false)
    }
    const closeOnEscape = (event) => {
      if (event.key !== 'Escape') return
      setOpen(false)
      button.current.focus()
    }
    document.addEventListener('pointerdown', closeOutside)
    document.addEventListener('focusin', closeOutside)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOutside)
      document.removeEventListener('focusin', closeOutside)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [open])

  async function handleLogOut() {
    setError('')
    try {
      const response = await logOut()
      if (response.ok) navigate('/login', { replace: true })
      else setError(SERVER_ERROR)
    } catch {
      setError(SERVER_ERROR)
    }
  }

  return (
    <div className="avatar-menu" ref={box}>
      <button
        className="avatar-menu__button"
        type="button"
        ref={button}
        aria-label="Your account"
        aria-expanded={open}
        aria-controls="avatar-menu"
        onClick={() => setOpen(!open)}
      >
        <Avatar key={connection?.avatar_url} name={name} url={connection?.avatar_url} />
      </button>
      {open && (
        <div className="avatar-menu__panel" id="avatar-menu">
          <p className="avatar-menu__name">
            <strong>{name}</strong>
            {username && <span>@{username}</span>}
          </p>
          <Link className="avatar-menu__item" to="/profile" onClick={close}>
            <User size={16} /> Profile
          </Link>
          <Link className="avatar-menu__item" to="/settings" onClick={close}>
            <Settings size={16} /> Settings
          </Link>
          <button className="avatar-menu__item" type="button" onClick={handleLogOut}>
            <LogOut size={16} /> Log out
          </button>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
        </div>
      )}
    </div>
  )
}

export default AvatarMenu
