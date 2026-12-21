import { useCallback, useState } from 'react'
import { Link, useParams } from 'react-router'
import { getRepo, getRepoTraffic, getStarHistory } from '../api.js'
import ChartSection from '../components/ChartSection.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import Readme from '../components/Readme.jsx'
import Referrers from '../components/Referrers.jsx'
import TrafficSection from '../components/TrafficSection.jsx'
import { DAY_MS, formatNumber } from '../format.js'
import { useApi } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'

const RANGES = [
  [14, 'Last 14 days'],
  [90, 'Last 90 days'],
  [365, 'Last year'],
]

const firstDay = (days) => new Date(Date.now() - (days - 1) * DAY_MS).toISOString().slice(0, 10)
const count = (amount, word) => `${formatNumber(amount)} ${word}${amount === 1 ? '' : 's'}`

function RangeSelect({ value, onChange }) {
  return (
    <select
      className="select"
      aria-label="Days shown"
      value={value}
      onChange={(event) => onChange(Number(event.target.value))}
    >
      {RANGES.map(([days, label]) => (
        <option key={days} value={days}>
          {label}
        </option>
      ))}
    </select>
  )
}

function RepoHistory({ id }) {
  const [range, setRange] = useState(90)
  const loadStars = useCallback(() => getStarHistory(id), [id])
  const loadTraffic = useCallback(() => getRepoTraffic(id, firstDay(range)), [id, range])
  const stars = useApi(loadStars)
  const traffic = useApi(loadTraffic)

  return (
    <>
      <TrafficSection
        title="Traffic"
        days={traffic.data?.days}
        error={traffic.error}
        onRetry={traffic.reload}
        emptyText="No traffic saved for these days. It is read once a day, for repos the GitHub App is installed on."
        controls={<RangeSelect value={range} onChange={setRange} />}
      />
      <div className="columns">
        <ChartSection
          title="Stars over time"
          note="Starts on the day this app first saw the repo."
          kind="history"
          name="Stars"
          days={stars.data?.map((day) => ({ date: day.date, value: day.count }))}
          error={stars.error}
          onRetry={stars.reload}
        />
        <Referrers items={traffic.data?.referrers} />
      </div>
    </>
  )
}

function Repo() {
  const { id } = useParams()
  const load = useCallback(() => getRepo(id), [id])
  const { data: repo, error, reload } = useApi(load)
  usePageTitle(repo?.name ?? 'Repo')

  if (!repo) {
    return (
      <>
        <h1 className="page__title">Repo</h1>
        {error === 'missing' && (
          <>
            <p>This repo is not in your list.</p>
            <Link className="button" to="/repos">
              See all repos
            </Link>
          </>
        )}
        {error === 'failed' && <LoadError what="This repo" onRetry={reload} />}
        {!error && <Loading what="this repo" size="chart" />}
      </>
    )
  }

  const facts = [count(repo.stars, 'star'), count(repo.forks, 'fork'), repo.language]

  return (
    <article>
      <header className="page__header">
        <h1 className="page__title">{repo.name}</h1>
        <a href={repo.url}>View on GitHub</a>
      </header>
      {repo.description && <p>{repo.description}</p>}
      <p className="note">{facts.filter(Boolean).join(', ')}</p>
      <RepoHistory id={id} />
      <section className="section" aria-labelledby="readme-title">
        <h2 className="section__title" id="readme-title">
          README
        </h2>
        {repo.readme_html ? (
          <Readme html={repo.readme_html} repoUrl={repo.url} />
        ) : (
          <p className="section__empty">This repo has no README.</p>
        )}
      </section>
    </article>
  )
}

export default Repo
