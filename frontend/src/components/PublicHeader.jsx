import { Link } from 'react-router'
import { useSession } from '../session.js'
import { useStickyHeader } from '../useStickyHeader.js'
import Mark from './Mark.jsx'

function PublicHeader({ children }) {
  const hasSession = useSession()
  const header = useStickyHeader()

  return (
    <header className="public-header sticky-header" ref={header}>
      <Link className="public-header__brand" to="/">
        <Mark /> <span className="public-header__name">Orrery</span>
      </Link>
      <nav className="public-header__nav" aria-label="Main">
        {children}
        <Link className="public-header__link" to={hasSession ? '/' : '/login'}>
          {hasSession ? 'Go to Overview' : 'Log in'}
        </Link>
        {!hasSession && (
          <Link className="button public-header__button" to="/signup">
            Sign up
          </Link>
        )}
      </nav>
    </header>
  )
}

export default PublicHeader
