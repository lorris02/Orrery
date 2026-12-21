import { Outlet } from 'react-router'
import Footer from './Footer.jsx'

const COLUMNS = 13
const GITHUB_COLUMNS = 2
const LEVELS = ['zero', 'low', 'medium', 'high', 'top']
const STEP_MS = 35

const SQUARES = Array.from({ length: COLUMNS * 7 }, (_, index) => {
  const column = index % COLUMNS
  const row = Math.floor(index / COLUMNS)
  const height = Math.sin(column * 0.7 + row * 1.9) + Math.sin(column * 1.3 - row * 0.8)
  const level = Math.min(4, Math.max(0, Math.round(1.6 + height * 1.1 + column * 0.06)))
  return {
    index,
    column,
    level: LEVELS[level],
    group: column < COLUMNS - GITHUB_COLUMNS ? 'kept' : 'github',
  }
})

function AuthLayout() {
  return (
    <div className="auth">
      <header className="auth__intro">
        <p className="auth__brand">GitHub Tracker</p>
        <p className="auth__promise">GitHub deletes your traffic after 14 days. Keep it here.</p>
        <div className="auth__days" aria-hidden="true">
          <p className="wall__sides">
            <span className="wall__side wall__side--kept">Only here</span>
            <span className="wall__side wall__side--github">Still on GitHub</span>
          </p>
          <div className="auth__wall">
            {SQUARES.map(({ index, column, level, group }) => (
              <span
                className={`auth__square wall__day--${group} wall__day--${level}`}
                key={index}
                style={{ animationDelay: `${column * STEP_MS}ms` }}
              />
            ))}
          </div>
        </div>
        <p className="auth__text">Views, clones, followers, stars and forks, saved every day.</p>
      </header>
      <main className="auth__main">
        <Outlet />
      </main>
      <Footer />
    </div>
  )
}

export default AuthLayout
