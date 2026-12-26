import { useVisitCount } from '../useVisitCount.js'
import Footer from './Footer.jsx'
import PublicHeader from './PublicHeader.jsx'

function PublicPage({ children }) {
  useVisitCount()

  return (
    <div className="standalone">
      <a className="skip-link" href="#main">
        Skip to content
      </a>
      <PublicHeader />
      <main className="standalone__main" id="main" tabIndex={-1}>
        {children}
      </main>
      <Footer />
    </div>
  )
}

export default PublicPage
