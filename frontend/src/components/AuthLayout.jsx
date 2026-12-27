import { Link, Outlet } from 'react-router'
import ExampleWall from './ExampleWall.jsx'
import Footer from './Footer.jsx'
import Mark from './Mark.jsx'

function AuthLayout() {
  return (
    <div className="auth">
      <header className="auth__intro">
        <Link className="auth__brand" to="/">
          <Mark /> Orrery
        </Link>
        <p className="auth__promise">GitHub deletes your traffic after 14 days. Keep it here.</p>
        <div className="auth__days">
          <ExampleWall />
        </div>
        <p className="auth__text">Views, clones, followers, stars, and forks, saved every day.</p>
      </header>
      <main className="auth__main" id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <Footer compact />
    </div>
  )
}

export default AuthLayout
