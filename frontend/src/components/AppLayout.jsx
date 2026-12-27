import { useEffect } from 'react'
import { Link, Outlet, useLocation } from 'react-router'
import { getCurrentUser, getGithubConnection, getRepos } from '../api.js'
import { setSession } from '../session.js'
import { useApi } from '../useApi.js'
import { useIsSlow } from '../useIsSlow.js'
import { useMilestones } from '../useMilestones.js'
import { useNotifications } from '../useNotifications.js'
import { useRefresh } from '../useRefresh.js'
import { useReloadOnReturn } from '../useReloadOnReturn.js'
import { useSavedAppearance } from '../useSavedAppearance.js'
import { useSessionEnd } from '../useSessionEnd.js'
import { useStickyHeader } from '../useStickyHeader.js'
import AvatarMenu from './AvatarMenu.jsx'
import Commands from './Commands.jsx'
import ErrorBoundary from './ErrorBoundary.jsx'
import Footer from './Footer.jsx'
import Mark from './Mark.jsx'
import SideMenu from './SideMenu.jsx'
import TimeAgo from './TimeAgo.jsx'

function AppLayout() {
  useSessionEnd()
  const notifications = useNotifications()
  const connection = useApi(getGithubConnection)
  const user = useApi(getCurrentUser)
  const repos = useApi(getRepos)
  const refresh = useRefresh({ connection, repos, notifications })
  const changeAppearance = useSavedAppearance(user.data)
  const header = useStickyHeader()
  const slow = useIsSlow(!user.data && !user.error)
  useReloadOnReturn(connection.reload)
  useMilestones(repos.data?.repos)
  const { pathname } = useLocation()
  const page = pathname.startsWith('/settings') ? '/settings' : pathname
  const unread = notifications.data?.unread_count ?? 0
  const checkedAt = connection.data?.checked_at
  const hasUser = Boolean(user.data)

  useEffect(() => {
    if (hasUser) setSession(true)
  }, [hasUser])

  return (
    <div className="app">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <header className="topbar sticky-header" ref={header}>
        <SideMenu unread={unread} />
        <Link className="topbar__brand" to="/">
          <Mark /> <span className="topbar__name">Orrery</span>
        </Link>
        {checkedAt && (
          <p className="topbar__note">
            <span className="topbar__word">Checked </span>
            <TimeAgo value={checkedAt} />
          </p>
        )}
        <Commands repos={repos.data?.repos ?? []} />
        <AvatarMenu connection={connection.data} user={user.data} />
      </header>
      <div className="app__content">
        <main className="app__main" id="main" tabIndex={-1}>
          <div role="status">
            {slow && <p className="notice">Still loading. This can take up to a minute.</p>}
          </div>
          <ErrorBoundary key={page}>
            <Outlet context={{ notifications, connection, user, repos, refresh, changeAppearance }} />
          </ErrorBoundary>
        </main>
        <Footer onAppearance={changeAppearance} />
      </div>
    </div>
  )
}

export default AppLayout
