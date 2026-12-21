import { Link } from 'react-router'
import PublicPage from '../components/PublicPage.jsx'
import { useSession } from '../session.js'
import { usePageTitle } from '../usePageTitle.js'

function NotFound() {
  const hasSession = useSession()
  usePageTitle('Page not found')

  return (
    <PublicPage>
      <h1 className="page__title">This page doesn’t exist</h1>
      <p>Check the address, or go back to {hasSession ? 'your overview' : 'the start page'}.</p>
      <Link className="button" to="/">
        {hasSession ? 'Go to Overview' : 'Go to the start page'}
      </Link>
    </PublicPage>
  )
}

export default NotFound
