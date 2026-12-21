import { getFollowerHistory } from '../api.js'
import { formatNumber } from '../format.js'
import { useApi } from '../useApi.js'
import { useMediaQuery } from '../useMediaQuery.js'
import ChartSection from './ChartSection.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'
import TrafficSection from './TrafficSection.jsx'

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

function Summary({ dashboard, children }) {
  const { data, error, reload } = dashboard
  const followers = useApi(getFollowerHistory)
  const onPhone = useMediaQuery('(width < 40rem)')

  return (
    <div className="detail">
      {error && !data ? (
        <>
          <LoadError what="Your overview" onRetry={reload} />
          {children}
        </>
      ) : (
        <>
          <TrafficSection
            title="Traffic of all repos"
            days={onPhone ? data?.traffic.slice(-PHONE_DAYS) : data?.traffic}
            emptyText="No traffic saved yet. It is read once a day, for repos the GitHub App is installed on."
          />
          {children}
          {data ? (
            <dl className="figures">
              <Figure
                label="Followers"
                value={data.followers}
                note={weekChange(data.followers_change)}
              />
              <Figure label="Stars" value={data.stars} note={weekChange(data.stars_change)} />
              <Figure label="Views" value={data.views} note="Last 14 days" />
              <Figure label="Clones" value={data.clones} note="Last 14 days" />
            </dl>
          ) : (
            <Loading what="your numbers" size="figures" />
          )}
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
  )
}

export default Summary
