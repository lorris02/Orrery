import { Link } from 'react-router'
import PublicPage from '../components/PublicPage.jsx'
import { usePageTitle } from '../usePageTitle.js'

function Message({ inApp }) {
  usePageTitle('Page not found')

  return (
    <>
      <h1 className="page__title">This page doesn’t exist</h1>
      <p>Check the address, or go back to {inApp ? 'your overview' : 'the start page'}.</p>
      <Link className="button" to="/">
        {inApp ? 'Go to Overview' : 'Go to the start page'}
      </Link>
    </>
  )
}

function NotFound({ inApp }) {
  if (inApp) {
    return (
      <div className="page">
        <Message inApp />
      </div>
    )
  }
  return (
    <PublicPage>
      <Message />
    </PublicPage>
  )
}

export default NotFound
