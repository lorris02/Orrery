import { useEffect } from 'react'
import { Link, useOutletContext } from 'react-router'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import TimeAgo from '../components/TimeAgo.jsx'
import { formatNextCheck, formatNumber } from '../format.js'
import { usePageTitle } from '../usePageTitle.js'

function RepoTable({ repos }) {
  return (
    <table className="table table--rows">
      <thead>
        <tr>
          <th scope="col">Name</th>
          <th className="table__number" scope="col">
            Views<span className="visually-hidden"> in 90 days</span>
          </th>
          <th className="table__number" scope="col">
            Stars
          </th>
          <th className="table__number" scope="col">
            Forks
          </th>
        </tr>
      </thead>
      <tbody>
        {repos.map((repo) => (
          <tr key={repo.id}>
            <td>
              <Link className="table__link" to={`/repos/${repo.id}`}>
                {repo.name}
              </Link>
              {repo.description && <p className="note">{repo.description}</p>}
              {repo.language && <p className="note">{repo.language}</p>}
            </td>
            <td className="table__number">
              {repo.views === null ? '–' : formatNumber(repo.views)}
            </td>
            <td className="table__number">{formatNumber(repo.stars)}</td>
            <td className="table__number">{formatNumber(repo.forks)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function CheckTimes({ connection }) {
  if (!connection?.checked_at) return null
  return (
    <p className="note">
      Last checked <TimeAgo value={connection.checked_at} />.{' '}
      {formatNextCheck(connection.next_check_at)}
    </p>
  )
}

function Repos() {
  const { repos, refresh, connection } = useOutletContext()
  const { data, error, reload } = repos
  const { running } = refresh
  usePageTitle('Repos')

  useEffect(() => {
    reload()
  }, [reload])

  return (
    <div className="page">
      <header className="page__header">
        <div>
          <h1 className="page__title">Repos</h1>
          <CheckTimes connection={connection.data} />
        </div>
        {connection.data?.username && (
          <button
            className="button button--secondary"
            type="button"
            disabled={running}
            onClick={refresh.start}
          >
            {running ? 'Refreshing…' : 'Refresh'}
          </button>
        )}
      </header>
      {data?.import_status === 'failed' && (
        <p className="notice">
          The last refresh didn’t finish. Try again, or reconnect GitHub in{' '}
          <Link to="/settings/github">Settings</Link>.
        </p>
      )}
      {error && !data && <LoadError what="Your repos" onRetry={reload} />}
      {!data && !error && <Loading what="your repos" size="list" />}
      {data?.repos.length === 0 && (
        <p className="section__empty" role="status">
          {running ? (
            'Reading your repos from GitHub…'
          ) : (
            <>
              No repos yet. Check that GitHub is connected in <Link to="/settings/github">Settings</Link>.
            </>
          )}
        </p>
      )}
      {data?.repos.length > 0 && <p className="note">Views are from the last 90 days.</p>}
      {data?.repos.length > 0 && <RepoTable repos={data.repos} />}
    </div>
  )
}

export default Repos
