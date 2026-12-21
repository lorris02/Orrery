import { Link } from 'react-router'
import Footer from '../components/Footer.jsx'
import { usePageTitle } from '../usePageTitle.js'

function NotFound() {
  usePageTitle('Page not found')

  return (
    <div className="standalone">
      <header className="topbar">
        <Link className="topbar__brand" to="/">
          GitHub Tracker
        </Link>
      </header>
      <main className="standalone__main">
        <h1 className="page__title">This page doesn’t exist</h1>
        <p>Check the address, or go back to your overview.</p>
        <Link className="button" to="/">
          Go to Overview
        </Link>
      </main>
      <Footer />
    </div>
  )
}

export default NotFound
