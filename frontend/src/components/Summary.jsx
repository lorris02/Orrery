import { useState } from 'react'
import { useOutletContext, useSearchParams } from 'react-router'
import { getFollowerHistory } from '../api.js'
import { formatNumber, toDateText } from '../format.js'
import { dailyTiming, trafficTiming } from '../timing.js'
import { useApi } from '../useApi.js'
import { useMediaQuery } from '../useMediaQuery.js'
import ChartSection from './ChartSection.jsx'
import Figure from './Figure.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'
import TrafficSection from './TrafficSection.jsx'

const PHONE_DAYS = 40

function weekChange(change) {
  if (change === 0) return 'No change in 7 days'
  return `${change > 0 ? '+' : '−'}${formatNumber(Math.abs(change))} in 7 days`
}

function Summary({ dashboard }) {
  const { data, error, reload } = dashboard
  const connection = useOutletContext().connection.data
  const followers = useApi(getFollowerHistory)
  const onPhone = useMediaQuery('(width < 40rem)')
  const [params, setParams] = useSearchParams()
  const [day, setDay] = useState(() => Date.parse(params.get('day')) || null)

  function selectDay(time) {
    setDay(time)
    // Also kept in the address, so going back from a repo shows the same day.
    setParams(time ? { day: toDateText(time) } : {}, { replace: true, preventScrollReset: true })
  }

  // Without any saved day the numbers are unknown, not zero.
  const traffic = (amount) => (data.traffic.length > 0 ? amount : null)
  const trafficNote = data?.traffic.length > 0 ? 'Last 14 days' : 'Nothing saved yet'

  return (
    <div className="detail">
      {error && !data ? (
        <LoadError what="Your overview" onRetry={reload} />
      ) : (
        <>
          <TrafficSection
            title="Traffic of all repos"
            note={data?.traffic.length > 1 && 'Select a day to see which repos it came from.'}
            days={onPhone ? data?.traffic.slice(-PHONE_DAYS) : data?.traffic}
            marked={day}
            onSelect={selectDay}
            emptyText={trafficTiming(connection)}
          />
          {data ? (
            <dl className="figures card">
              <Figure
                label="Followers"
                value={data.followers}
                note={weekChange(data.followers_change)}
              />
              <Figure label="Stars" value={data.stars} note={weekChange(data.stars_change)} />
              <Figure label="Views" value={traffic(data.views)} note={trafficNote} />
              <Figure label="Clones" value={traffic(data.clones)} note={trafficNote} />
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
        emptyText={dailyTiming(connection, 'Followers')}
      />
    </div>
  )
}

export default Summary
