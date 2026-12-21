import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router'
import { logOut } from '../api.js'
import { SERVER_ERROR } from '../useApi.js'

const PAGES = [
  ['/', 'Overview'],
  ['/repos', 'Repos'],
  ['/settings', 'Settings'],
]

function Header({ unread }) {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()
  const close = () => setOpen(false)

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
    <header className="header">
      <div className="header__inner">
        <Link className="header__brand" to="/" onClick={close}>
          GitHub Tracker
        </Link>
        <button
          className="header__toggle"
          type="button"
          aria-expanded={open}
          aria-controls="menu"
          onClick={() => setOpen(!open)}
        >
          Menu{unread > 0 && <span className="header__count">, {unread} new</span>}
        </button>
        <nav
          className={open ? 'header__menu header__menu--open' : 'header__menu'}
          id="menu"
          aria-label="Main"
        >
          {PAGES.map(([path, label]) => (
            <NavLink className="header__link" key={path} to={path} onClick={close}>
              {label}
            </NavLink>
          ))}
          <button className="header__link" type="button" onClick={handleLogOut}>
            Log out
          </button>
        </nav>
      </div>
      {error && (
        <p className="header__error" role="alert">
          {error}
        </p>
      )}
    </header>
  )
}

export default Header
