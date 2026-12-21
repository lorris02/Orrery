import { Link } from 'react-router'
import { useSession } from '../session.js'

function PublicHeader({ children }) {
  const hasSession = useSession()

  return (
    <header className="public-header">
      <Link className="public-header__brand" to="/">
        GitHub Tracker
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
