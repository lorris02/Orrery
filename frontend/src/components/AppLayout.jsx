import { Outlet, useLocation } from 'react-router'
import { useNotifications } from '../useNotifications.js'
import ErrorBoundary from './ErrorBoundary.jsx'
import Header from './Header.jsx'
import SlowNotice from './SlowNotice.jsx'

function AppLayout() {
  const notifications = useNotifications()
  const { pathname } = useLocation()

  return (
    <>
      <Header unread={notifications.data?.unread_count ?? 0} />
      <main className="page">
        <SlowNotice waiting={!notifications.data && !notifications.error} />
        <ErrorBoundary key={pathname}>
          <Outlet context={notifications} />
        </ErrorBoundary>
      </main>
    </>
  )
}

export default AppLayout
