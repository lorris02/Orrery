import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { getRepos, importRepos } from '../api.js'
import RepoStats from '../components/RepoStats.jsx'
import { SERVER_ERROR, useApi } from '../useApi.js'

const POLL_MS = 2000

const IMPORT_ERROR = {
  409: 'Connect GitHub in Settings first, or wait for the current import to finish.',
  429: 'Too many imports. Try again in 15 minutes.',
}

function Repos() {
  const { data, error, reload } = useApi(getRepos)
  const [importError, setImportError] = useState('')
  const running = data?.import_status === 'running'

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
    <section>
      <header className="toolbar">
        <h2 className="toolbar__title">Your repos</h2>
        <button
          className="button button--secondary button--inline"
          type="button"
          disabled={!data || running}
          onClick={handleImport}
        >
          {running ? 'Importing…' : 'Import repos'}
        </button>
      </header>
      {(error || importError) && (
        <p className="card__notice" role="alert">
          {error || importError}
        </p>
      )}
      {data?.import_status === 'failed' && (
        <p className="card__notice" role="alert">
          The last import didn&apos;t finish. Try again, or reconnect GitHub in{' '}
          <Link to="/settings">Settings</Link>.
        </p>
      )}
      {!data && !error && <p className="card__notice">Loading…</p>}
      {data?.repos.length === 0 && (
        <p className="card__notice" role="status">
          {running ? (
            'Importing your repos from GitHub…'
          ) : (
            <>
              No repos yet. Check that GitHub is connected in <Link to="/settings">Settings</Link>.
            </>
          )}
        </p>
      )}
      <ul className="repo-list">
        {data?.repos.map((repo) => (
          <li className="card repo-list__item" key={repo.id}>
            <h3 className="card__subtitle">
              <Link to={`/repos/${repo.id}`}>{repo.name}</Link>
            </h3>
            {repo.description && <p className="card__notice">{repo.description}</p>}
            <RepoStats repo={repo} />
          </li>
        ))}
      </ul>
    </section>
  )
}

export default Repos
