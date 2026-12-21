import { Link, useOutletContext } from 'react-router'
import { API_URL, getDashboard, getFollowerHistory } from '../api.js'
import ChartSection from '../components/ChartSection.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import Notifications from '../components/Notifications.jsx'
import TrafficSection from '../components/TrafficSection.jsx'
import { formatAgo, formatNumber } from '../format.js'
import { useApi } from '../useApi.js'
import { useMediaQuery } from '../useMediaQuery.js'
import { usePageTitle } from '../usePageTitle.js'

const PHONE_DAYS = 40

function weekChange(change) {
  if (change === 0) return 'No change in 7 days'
  return `${change > 0 ? '+' : '−'}${formatNumber(Math.abs(change))} in 7 days`
}

function Figure({ label, value, note }) {
  return (
    <div className="figures__item">
      <dt className="figures__label">{label}</dt>
      <dd className="figures__value">{value === null ? '–' : formatNumber(value)}</dd>
      <dd className="figures__note">{note}</dd>
    </div>
  )
}

function Figures({ data }) {
  return (
    <dl className="figures">
      <Figure label="Followers" value={data.followers} note={weekChange(data.followers_change)} />
      <Figure label="Stars" value={data.stars} note={weekChange(data.stars_change)} />
      <Figure label="Views" value={data.views} note="Last 14 days" />
      <Figure label="Clones" value={data.clones} note="Last 14 days" />
    </dl>
  )
}

function Overview() {
  const { data, error, reload } = useApi(getDashboard)
  const followers = useApi(getFollowerHistory)
  const notifications = useOutletContext()
  const onPhone = useMediaQuery('(width < 40rem)')
  usePageTitle('Overview')

  if (data && !data.connected) {
    return (
      <>
        <h1 className="page__title">Overview</h1>
        <p>
          Connect GitHub to start saving your followers, stars and traffic. The app only asks for
          read-only access.
        </p>
        <a className="button" href={`${API_URL}/github/connect`}>
          Connect GitHub
        </a>
      </>
    )
  }

  return (
    <>
      <header className="page__header">
        <h1 className="page__title">Overview</h1>
        {data?.updated_at && (
          <p className="note">
            Updated <time dateTime={data.updated_at}>{formatAgo(data.updated_at)}</time>
          </p>
        )}
      </header>
      {data?.needs_reconnect && (
        <section className="notice notice--action" aria-labelledby="stopped-title">
          <h2 className="notice__title" id="stopped-title">
            Tracking has stopped
          </h2>
          <p>
            GitHub Tracker no longer has access to your GitHub account. Reconnect it to continue.
            Your saved history is still here.
          </p>
          <Link className="button" to="/settings">
            Go to Settings
          </Link>
        </section>
      )}
      <div className="overview">
        <div className="overview__main">
          {error && !data ? (
            <LoadError what="Your overview" onRetry={reload} />
          ) : (
            <>
              {data ? <Figures data={data} /> : <Loading what="your numbers" size="figures" />}
              <TrafficSection
                title="Traffic, all repos"
                days={onPhone ? data?.traffic.slice(-PHONE_DAYS) : data?.traffic}
                emptyText="No traffic saved yet. It is read once a day, for repos the GitHub App is installed on."
              />
            </>
          )}
          <ChartSection
            title="Follower growth"
            kind="history"
            name="Followers"
            days={followers.data?.map((day) => ({ date: day.date, value: day.count }))}
            error={followers.error}
            onRetry={followers.reload}
            emptyText="The first follower check runs within the hour."
          />
        </div>
        <Notifications {...notifications} />
      </div>
    </>
  )
}

export default Overview
