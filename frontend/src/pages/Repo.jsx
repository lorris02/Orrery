import { useCallback, useState } from 'react'
import { GitFork, Star } from 'lucide-react'
import { Link, useOutletContext, useParams, useSearchParams } from 'react-router'
import { getRepo, getRepoTraffic, getStarHistory } from '../api.js'
import ChartSection from '../components/ChartSection.jsx'
import ExternalLink from '../components/ExternalLink.jsx'
import Language from '../components/Language.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import Readme from '../components/Readme.jsx'
import Referrers from '../components/Referrers.jsx'
import TrafficSection from '../components/TrafficSection.jsx'
import Wall from '../components/Wall.jsx'
import { daysAgo, formatChartDay, formatCount } from '../format.js'
import { dailyTiming, trafficTiming } from '../timing.js'
import { useApi } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'

const RANGES = [
  [14, 'Last 14 days'],
  [90, 'Last 90 days'],
  [365, 'Last year'],
]

const LONGEST_RANGE = 365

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
  const connection = useOutletContext().connection.data
  const [range, setRange] = useState(90)
  const loadStars = useCallback(() => getStarHistory(id), [id])
  const loadTraffic = useCallback(() => getRepoTraffic(id, daysAgo(LONGEST_RANGE - 1)), [id])
  const stars = useApi(loadStars)
  const traffic = useApi(loadTraffic)
  const [firstDay, setFirstDay] = useState(() => daysAgo(range - 1))
  const saved = traffic.data?.days
  const [params] = useSearchParams()
  const day = Date.parse(params.get('day')) || null

  function showRange(days) {
    setRange(days)
    setFirstDay(daysAgo(days - 1))
  }

  return (
    <>
      {saved?.length !== 0 && (
        <section className="section card">
          <h2 className="section__title">Last 13 weeks</h2>
          {traffic.error && !saved && <LoadError what="The days" onRetry={traffic.retry} />}
          {!saved && !traffic.error && <Loading what="the days" size="chart" />}
          {saved && <Wall key={day} saved={saved} selected={day} />}
        </section>
      )}
      <TrafficSection
        title="Traffic"
        note={
          saved?.[0]?.date > firstDay &&
          `Saved since ${formatChartDay(Date.parse(saved[0].date))}.`
        }
        days={saved?.filter((day) => day.date >= firstDay)}
        marked={day}
        error={traffic.error}
        onRetry={traffic.retry}
        emptyText={trafficTiming(connection)}
        controls={<RangeSelect value={range} onChange={showRange} />}
      />
      <div className="columns">
        <ChartSection
          title="Stars over time"
          note="Starts on the day this app first saw the repo."
          kind="history"
          name="Stars"
          days={stars.data?.map((day) => ({ date: day.date, value: day.count }))}
          error={stars.error}
          onRetry={stars.retry}
          emptyText={dailyTiming(connection, 'Stars')}
        />
        <Referrers items={traffic.data?.referrers} />
      </div>
    </>
  )
}

function Content({ id, repo }) {
  return (
    <>
      {repo.description && <p>{repo.description}</p>}
      <ul className="facts">
        <li className="facts__item facts__item--star">
          <Star size={16} /> {formatCount(repo.stars, 'star')}
        </li>
        <li className="facts__item">
          <GitFork size={16} /> {formatCount(repo.forks, 'fork')}
        </li>
        {repo.language && (
          <li className="facts__item">
            <Language name={repo.language} />
          </li>
        )}
      </ul>
      <RepoHistory id={id} />
      <section className="section card" aria-labelledby="readme-title">
        <h2 className="section__title" id="readme-title">
          README
        </h2>
        {repo.readme_html ? (
          <Readme html={repo.readme_html} repoUrl={repo.url} />
        ) : (
          <p className="section__empty">This repo has no README.</p>
        )}
      </section>
    </>
  )
}

function Repo() {
  const { id } = useParams()
  const load = useCallback(() => getRepo(id), [id])
  const { data: repo, error, retry } = useApi(load)
  const { repos } = useOutletContext()
  const known = repos.data?.repos.find((item) => String(item.id) === id)
  const name = repo?.name ?? known?.name ?? 'Repo'
  usePageTitle(name)

  // The title stays the same element while the repo loads, because it can have the focus.
  return (
    <article className="page">
      <header className="page__header">
        <h1 className="page__title">{name}</h1>
        {repo && (
          <ExternalLink className="button button--secondary" href={repo.url}>
            View on GitHub
          </ExternalLink>
        )}
      </header>
      {repo && <Content id={id} repo={repo} />}
      {error === 'missing' && (
        <>
          <p>This repo isn’t in your list.</p>
          <Link className="button" to="/repos">
            See all repos
          </Link>
        </>
      )}
      {error === 'failed' && !repo && <LoadError what="This repo" onRetry={retry} />}
      {!error && !repo && <Loading what="this repo" size="chart" />}
    </article>
  )
}

export default Repo
