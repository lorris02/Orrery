import { GitFork, Star } from 'lucide-react'
import { Link } from 'react-router'
import { formatNumber, formatUpdated } from '../format.js'
import Language from './Language.jsx'
import RecentViews from './RecentViews.jsx'

function RepoRow({ repo }) {
  return (
    <li className="repo-row">
      <div className="repo-row__about">
        <h2 className="repo-row__name">
          <Link className="repo-row__link" to={`/repos/${repo.id}`}>
            {repo.name}
          </Link>
        </h2>
        {repo.description && <p className="repo-row__text">{repo.description}</p>}
      </div>
      <ul className="facts repo-row__facts">
        {repo.language && (
          <li className="facts__item facts__item--language">
            <Language name={repo.language} />
          </li>
        )}
        <li className="facts__item facts__item--star">
          <Star size={16} /> {formatNumber(repo.stars)}
          <span className="visually-hidden"> stars</span>
        </li>
        <li className="facts__item facts__item--fork">
          <GitFork size={16} /> {formatNumber(repo.forks)}
          <span className="visually-hidden"> forks</span>
        </li>
        {repo.pushed_at && (
          <li className="facts__item repo-row__updated">
            <span>
              Updated <time dateTime={repo.pushed_at}>{formatUpdated(repo.pushed_at)}</time>
            </span>
          </li>
        )}
      </ul>
      <div className="repo-row__views">
        <RecentViews values={repo.daily_views} total={repo.views} />
      </div>
    </li>
  )
}

export default RepoRow
