import { useEffect } from 'react'
import { Link, useOutletContext } from 'react-router'
import BusyButton from '../components/BusyButton.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import RepoList from '../components/RepoList.jsx'
import TimeAgo from '../components/TimeAgo.jsx'
import { formatNextCheck } from '../format.js'
import { usePageTitle } from '../usePageTitle.js'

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
      {data?.repos.length > 0 && <RepoList repos={data.repos} />}
    </div>
  )
}

export default Repos
