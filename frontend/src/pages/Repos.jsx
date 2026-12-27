import { useEffect } from 'react'
import { Link, useOutletContext } from 'react-router'
import { API_URL } from '../api.js'
import BusyButton from '../components/BusyButton.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import RepoList from '../components/RepoList.jsx'
import TimeAgo from '../components/TimeAgo.jsx'
import { formatNextCheck } from '../format.js'
import { usePageTitle } from '../usePageTitle.js'
import { useVisitNumber } from '../visitNumber.js'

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
  const { data, error, reload, retry } = repos
  const { running, failed } = refresh
  const visit = useVisitNumber()
  usePageTitle('Repos')

  useEffect(() => {
    reload()
  }, [reload])

  return (
    <div className="page">
      <header className="page__header">
        <div className="page__heading">
          <h1 className="page__title">Repos</h1>
          <CheckTimes connection={connection.data} />
        </div>
        {connection.data?.username && (
          <BusyButton
            className="button button--secondary"
            type="button"
            busy={running}
            failed={failed}
            onClick={refresh.start}
          >
            {running ? 'Refreshing…' : 'Refresh'}
          </BusyButton>
        )}
      </header>
      {data?.import_status === 'failed' && (
        <p className="notice">
          The last refresh didn’t finish. Try again, or reconnect GitHub in{' '}
          <Link to="/settings/github">Settings</Link>.
        </p>
      )}
      {error && !data && <LoadError what="Your repos" onRetry={retry} />}
      {!data && !error && <Loading what="your repos" size="repos" />}
      {data?.repos.length === 0 && connection.data && !connection.data.username && (
        <div className="section__empty">
          <p>Your repos show up here after you connect GitHub.</p>
          <a className="button" href={`${API_URL}/github/connect`}>
            Connect GitHub
          </a>
        </div>
      )}
      {data?.repos.length === 0 && connection.data?.username && (
        <p className="section__empty" role="status">
          {running
            ? 'Reading your repos from GitHub…'
            : 'No public repos found on your GitHub account.'}
        </p>
      )}
      {data?.repos.length > 0 && <RepoList key={visit} repos={data.repos} />}
    </div>
  )
}

export default Repos
