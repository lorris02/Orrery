import { useCallback, useState } from 'react'
import { getRepoTraffic, getStarHistory } from '../api.js'
import { useApi } from '../useApi.js'
import ChartCard from './ChartCard.jsx'

const DAY_MS = 24 * 60 * 60 * 1000
const RANGES = [
  [14, 'Last 14 days'],
  [90, 'Last 90 days'],
  [365, 'Last year'],
]
const NO_TRAFFIC =
  'No traffic saved for these days. It is read once a day, for repos the GitHub App is installed on.'

const firstDay = (days) => new Date(Date.now() - days * DAY_MS).toISOString().slice(0, 10)

function RepoCharts({ id }) {
  const [range, setRange] = useState(RANGES[1][0])
  const loadStars = useCallback(() => getStarHistory(id), [id])
  const loadTraffic = useCallback(() => getRepoTraffic(id, firstDay(range)), [id, range])
  const stars = useApi(loadStars)
  const traffic = useApi(loadTraffic)
  const pick = (key) => traffic.data?.days.map((day) => ({ date: day.date, value: day[key] }))

  return (
    <>
      <ChartCard
        title="Star history"
        note="Starts on the day this app first saw the repo."
        name="Stars"
        days={stars.data?.map((day) => ({ date: day.date, value: day.count }))}
        error={stars.error}
      />
      <div className="toolbar toolbar--spaced">
        <h2 className="toolbar__title">Traffic</h2>
        <label className="range">
          Show
          <select
            className="range__select"
            value={range}
            onChange={(event) => setRange(Number(event.target.value))}
          >
            {RANGES.map(([days, label]) => (
              <option key={days} value={days}>
                {label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <div className="chart-grid">
        <ChartCard
          title="Views"
          name="Views"
          kind="bar"
          days={pick('views')}
          error={traffic.error}
          emptyText={NO_TRAFFIC}
        />
        <ChartCard
          title="Clones"
          name="Clones"
          kind="bar"
          days={pick('clones')}
          error={traffic.error}
          emptyText={NO_TRAFFIC}
        />
      </div>
      {traffic.data?.referrers.length > 0 && (
        <section className="card card--spaced">
          <h3 className="card__subtitle">Where visitors came from</h3>
          <p className="chart__note">GitHub&apos;s totals for the 14 days before the last reading.</p>
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Site</th>
                <th scope="col">Views</th>
                <th scope="col">Visitors</th>
              </tr>
            </thead>
            <tbody>
              {traffic.data.referrers.map((item) => (
                <tr key={item.referrer}>
                  <td>{item.referrer}</td>
                  <td>{item.count.toLocaleString()}</td>
                  <td>{item.uniques.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  )
}

export default RepoCharts
