import { Link } from 'react-router'
import { getDashboard, getFollowerHistory } from '../api.js'
import { useApi } from '../useApi.js'
import ChartCard from './ChartCard.jsx'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })
const NO_TRAFFIC =
  'No traffic saved yet. It is read once a day, for repos the GitHub App is installed on.'

function weekChange(change) {
  if (change === 0) return 'No change in 7 days'
  return `${change > 0 ? '+' : '−'}${Math.abs(change).toLocaleString()} in 7 days`
}

function Tile({ label, value, note }) {
  return (
    <div className="card tile">
      <dt className="tile__label">{label}</dt>
      <dd className="tile__value">{value?.toLocaleString() ?? '–'}</dd>
      {note && <dd className="tile__note">{note}</dd>}
    </div>
  )
}

function Dashboard() {
  const { data, error } = useApi(getDashboard)
  const followers = useApi(getFollowerHistory)
  const pick = (key) => data?.traffic.map((day) => ({ date: day.date, value: day[key] }))

  if (data && !data.connected) {
    return (
      <section className="card">
        <h2 className="card__title">Dashboard</h2>
        <p className="card__notice">Connect GitHub to see your followers, stars and traffic.</p>
        <Link className="button" to="/settings">
          Go to Settings
        </Link>
      </section>
    )
  }

  return (
    <section>
      <header className="toolbar">
        <h2 className="toolbar__title">Dashboard</h2>
        {data?.updated_at && (
          <p className="chart__note">
            Last updated{' '}
            <time dateTime={data.updated_at}>{dateFormat.format(new Date(data.updated_at))}</time>
          </p>
        )}
      </header>
      {error && (
        <p className="card__notice" role="alert">
          {error}
        </p>
      )}
      {!data && !error && <p className="card__notice">Loading…</p>}
      {data?.needs_reconnect && (
        <section className="card card--spaced">
          <h3 className="card__subtitle">Tracking has stopped</h3>
          <p className="card__text">
            GitHub Tracker no longer has access to your GitHub account. Reconnect it to continue.
            Your saved history is still here.
          </p>
          <Link className="button" to="/settings">
            Go to Settings
          </Link>
        </section>
      )}
      {data && (
        <>
          <dl className="tiles">
            <Tile
              label="Followers"
              value={data.followers}
              note={weekChange(data.followers_change)}
            />
            <Tile label="Stars" value={data.stars} note={weekChange(data.stars_change)} />
            <Tile label="Views" value={data.views} note="Last 14 days" />
            <Tile label="Clones" value={data.clones} note="Last 14 days" />
          </dl>
          <div className="chart-grid">
            <ChartCard
              title="Follower growth"
              name="Followers"
              days={followers.data?.map((day) => ({ date: day.date, value: day.count }))}
              error={followers.error}
              emptyText="The first follower check runs within the hour."
            />
            <ChartCard
              title="Views, all repos"
              name="Views"
              kind="bar"
              days={pick('views')}
              emptyText={NO_TRAFFIC}
            />
            <ChartCard
              title="Clones, all repos"
              name="Clones"
              kind="bar"
              days={pick('clones')}
              emptyText={NO_TRAFFIC}
            />
          </div>
        </>
      )}
    </section>
  )
}

export default Dashboard
