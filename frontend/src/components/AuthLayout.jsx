import { Outlet } from 'react-router'

function AuthLayout() {
  return (
    <div className="auth">
      <header className="auth__intro">
        <p className="auth__brand">GitHub Tracker</p>
        <p className="auth__promise">Keep your GitHub history</p>
        <p className="auth__text">
          GitHub deletes traffic after 14 days. GitHub Tracker saves it every day, along with
          followers, stars and forks.
        </p>
      </header>
      <main className="auth__main">
        <Outlet />
      </main>
    </div>
  )
}

export default AuthLayout
