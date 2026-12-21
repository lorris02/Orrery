import { Link, Outlet, useLocation } from 'react-router'
import { getCurrentUser, getGithubConnection, getRepos } from '../api.js'
import { formatAgo } from '../format.js'
import { useApi } from '../useApi.js'
import { useNotifications } from '../useNotifications.js'
import { useSavedAppearance } from '../useSavedAppearance.js'
import AvatarMenu from './AvatarMenu.jsx'
import ErrorBoundary from './ErrorBoundary.jsx'
import Footer from './Footer.jsx'
import MainNav from './MainNav.jsx'
import SlowNotice from './SlowNotice.jsx'

function AppLayout() {
  const notifications = useNotifications()
  const connection = useApi(getGithubConnection)
  const user = useApi(getCurrentUser)
  const repos = useApi(getRepos)
  const appearance = useSavedAppearance(user.data)
  const { pathname } = useLocation()
  const page = pathname.startsWith('/settings') ? '/settings' : pathname
  const unread = notifications.data?.unread_count ?? 0
  const checkedAt = connection.data?.checked_at

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="topbar">
        <Link className="topbar__brand" to="/">
          GitHub Tracker
        </Link>
        {checkedAt && (
          <p className="topbar__note">
            <span className="topbar__word">Checked </span>
            <time dateTime={checkedAt}>{formatAgo(checkedAt)}</time>
          </p>
        )}
        <AvatarMenu connection={connection.data} user={user.data} />
      </header>
      <div className="sidebar">
        <MainNav block="sidebar__nav" unread={unread} />
      </div>
      <div className="app__content">
        <main className="app__main" id="main" tabIndex={-1}>
          <SlowNotice waiting={!notifications.data && !notifications.error} />
          <ErrorBoundary key={page}>
            <Outlet context={{ notifications, connection, user, repos, appearance }} />
          </ErrorBoundary>
        </main>
        <Footer onAppearance={appearance.change} />
      </div>
      <MainNav block="bottom-nav" unread={unread} />
    </div>
  )
}

export default AppLayout
