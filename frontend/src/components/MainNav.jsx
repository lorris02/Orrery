import { NavLink } from 'react-router'
import { PAGES } from '../places.js'

function MainNav({ block, unread }) {
  return (
    <nav className={block} aria-label="Main">
      {PAGES.map((page) => (
        <NavLink className="nav-link" key={page.path} to={page.path}>
          <page.Icon size={18} />
          <span className="nav-link__label">{page.label}</span>
          {page.path === '/' && unread > 0 && (
            <span className="nav-link__count">
              {unread > 99 ? '99+' : unread}
              <span className="visually-hidden"> unread</span>
            </span>
          )}
        </NavLink>
      ))}
    </nav>
  )
}

export default MainNav
