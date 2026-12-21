import { Link } from 'react-router'
import { formatNumber } from '../format.js'
import MainNav from './MainNav.jsx'

const MOST_SHOWN = 8

function Sidebar({ repos, unread }) {
  const viewed = (repos ?? [])
    .filter((repo) => repo.views !== null)
    .toSorted((a, b) => b.views - a.views)
    .slice(0, MOST_SHOWN)

  return (
    <div className="sidebar">
      <MainNav block="sidebar__nav" unread={unread} />
      {viewed.length > 0 && (
        <section className="sidebar__repos" aria-labelledby="sidebar-title">
          <h2 className="sidebar__title" id="sidebar-title">
            Views in 90 days
          </h2>
          <ul className="sidebar__list">
            {viewed.map((repo) => (
              <li key={repo.id}>
                <Link className="sidebar__repo" to={`/repos/${repo.id}`}>
                  <span className="sidebar__name">{repo.name}</span>
                  <span className="sidebar__views">{formatNumber(repo.views)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}

export default Sidebar
