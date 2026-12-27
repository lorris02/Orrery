import { useState } from 'react'
import { useOutletContext, useSearchParams } from 'react-router'
import { getFollowerHistory } from '../api.js'
import {
  DAY_MS,
  GITHUB_DAYS,
  formatCount,
  formatNumber,
  isOnGithub,
  startOfUtcDay,
  toDateText,
} from '../format.js'
import { dailyTiming, trafficTiming } from '../timing.js'
import { useApi } from '../useApi.js'
import { useMediaQuery } from '../useMediaQuery.js'
import ChartSection from './ChartSection.jsx'
import Figure from './Figure.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'
import TrafficSection from './TrafficSection.jsx'

const PHONE_DAYS = 40

const sum = (days, kind) => days.reduce((total, day) => total + day[kind], 0)
const daysBefore = (count) => startOfUtcDay(Date.now()) - count * DAY_MS

function describeKept(days) {
  if (days.length === 0) return 'GitHub still has all your days'
  return `${formatCount(days.length, 'day')} GitHub has deleted`
}

function compare(traffic, kind, now) {
  const before = traffic.filter((day) => {
    const time = Date.parse(day.date)
    return time > daysBefore(2 * GITHUB_DAYS) && time <= daysBefore(GITHUB_DAYS)
  })
  // With days missing the two weeks before would look too low.
  if (before.length < GITHUB_DAYS) return 'Last 14 days'
  const change = now - sum(before, kind)
  if (change === 0) return 'Same as the 14 days before'
  return `${formatNumber(Math.abs(change))} ${change > 0 ? 'more' : 'fewer'} than the 14 days before`
}

function TrafficFigures({ data }) {
  const { traffic, views, clones } = data
  if (traffic.length === 0) return null
  const kept = traffic.filter((day) => !isOnGithub(Date.parse(day.date)))

  return (
    <dl className="figures figures--traffic card">
      <Figure label="Views saved only here" value={sum(kept, 'views')} note={describeKept(kept)} kept />
      <Figure label="Views in 14 days" value={views} note={compare(traffic, 'views', views)} />
      <Figure label="Clones in 14 days" value={clones} note={compare(traffic, 'clones', clones)} />
    </dl>
  )
}

function Summary({ dashboard }) {
  const { data, error, retry } = dashboard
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

  return (
    <div className="detail">
      {error && !data ? (
        <LoadError what="Your overview" onRetry={retry} />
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
          {data ? <TrafficFigures data={data} /> : <Loading what="your numbers" size="figures" />}
        </>
      )}
      <ChartSection
        title="Followers"
        kind="history"
        name="Followers"
        days={followers.data?.map((day) => ({ date: day.date, value: day.count }))}
        error={followers.error}
        onRetry={followers.retry}
        emptyText={dailyTiming(connection, 'Followers')}
      />
    </div>
  )
}

export default Summary
