import { useState } from 'react'
import { LogOut, Settings, User } from 'lucide-react'
import { Link, useNavigate } from 'react-router'
import { logOut } from '../api.js'
import { setSession } from '../session.js'
import { GENERAL_ERROR } from '../useApi.js'
import Avatar from './Avatar.jsx'
import Popover from './Popover.jsx'

const PAGES = [
  { path: '/profile', label: 'Profile', Icon: User },
  { path: '/settings', label: 'Settings', Icon: Settings },
]

function AvatarMenu({ connection, user }) {
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const username = connection?.username
  const name = connection?.name ?? username ?? user?.email ?? 'Your account'

  async function handleLogOut() {
    setError('')
    try {
      const response = await logOut()
      if (!response.ok) {
        setError(GENERAL_ERROR)
        return
      }
      setSession(false)
      navigate('/login', { replace: true })
    } catch {
      setError(GENERAL_ERROR)
    }
  }

  return (
    <Popover
      label="Your account"
      icon={<Avatar key={connection?.avatar_url} name={name} url={connection?.avatar_url} />}
      header={
        <p className="popover__name">
          <strong>{name}</strong>
          {username && <span>@{username}</span>}
        </p>
      }
      footer={
        error && (
          <p className="error popover__error" role="alert">
            {error}
          </p>
        )
      }
    >
      {PAGES.map((page) => (
        <Link
          className="popover__item"
          role="menuitem"
          tabIndex={-1}
          to={page.path}
          key={page.path}
        >
          <page.Icon size={16} /> {page.label}
        </Link>
      ))}
      <button
        className="popover__item"
        type="button"
        role="menuitem"
        tabIndex={-1}
        data-stays-open
        onClick={handleLogOut}
      >
        <LogOut size={16} /> Log out
      </button>
    </Popover>
  )
}

export default AvatarMenu
