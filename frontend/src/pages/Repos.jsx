import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import { importRepos } from '../api.js'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import { formatNumber } from '../format.js'
import { SERVER_ERROR } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'

const POLL_MS = 2000

const IMPORT_ERROR = {
  409: 'Connect GitHub in Settings first, or wait for the current refresh to finish.',
  429: 'Too many refreshes. Try again in 15 minutes.',
}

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

function Repos() {
  const { data, error, reload } = useOutletContext().repos
  const [importError, setImportError] = useState('')
  const running = data?.import_status === 'running'
  usePageTitle('Repos')

  useEffect(() => {
    reload()
  }, [reload])

  useEffect(() => {
    if (!running) return undefined
    const timer = setInterval(reload, POLL_MS)
    return () => clearInterval(timer)
  }, [running, reload])

  async function handleImport() {
    setImportError('')
    try {
      const response = await importRepos()
      if (!response.ok) setImportError(IMPORT_ERROR[response.status] ?? SERVER_ERROR)
      reload()
    } catch {
      setImportError(SERVER_ERROR)
    }
  }

  return (
    <div className="page">
      <header className="page__header">
        <h1 className="page__title">Repos</h1>
        <button
          className="button button--secondary"
          type="button"
          disabled={!data || running}
          onClick={handleImport}
        >
          {running ? 'Refreshing…' : 'Refresh'}
        </button>
      </header>
      {importError && (
        <p className="error" role="alert">
          {importError}
        </p>
      )}
      {data?.import_status === 'failed' && (
        <p className="error" role="alert">
          The last refresh didn&apos;t finish. Try again, or reconnect GitHub in{' '}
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
