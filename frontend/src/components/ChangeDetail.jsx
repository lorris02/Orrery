import { useCallback, useEffect, useRef } from 'react'
import { ArrowLeft } from 'lucide-react'
import { Link, useNavigate, useOutletContext } from 'react-router'
import { getFollowerHistory, getRepoTraffic, getStarHistory } from '../api.js'
import { daysAgo, formatDay, formatNumber, formatTime, startOfUtcDay } from '../format.js'
import { dailyTiming, trafficTiming } from '../timing.js'
import { useApi } from '../useApi.js'
import { startAtTop } from '../useFadedLocation.js'
import { visitNumber } from '../visitNumber.js'
import Avatar from './Avatar.jsx'
import ChangeMark from './ChangeMark.jsx'
import ChangeText from './ChangeText.jsx'
import ChartSection from './ChartSection.jsx'
import ExternalLink from './ExternalLink.jsx'
import Referrers from './Referrers.jsx'

const CHART_DAYS = 90
const profileUrl = (login) => `https://github.com/${encodeURIComponent(login)}`
const valueOn = (days, time) => days?.find((day) => Date.parse(day.date) === time)?.value

function FollowerHistory({ marked }) {
  const { data, error, retry } = useApi(getFollowerHistory)
  const days = data?.map((day) => ({ date: day.date, value: day.count }))
  const total = valueOn(days, marked)

  return (
    <ChartSection
      title="Followers"
      note={total !== undefined && `${formatNumber(total)} on that day.`}
      kind="history"
      name="Followers"
      days={days}
      marked={marked}
      error={error}
      onRetry={retry}
      emptyText="The first follower check runs within the hour."
    />
  )
}

function RepoStars({ id, name, marked }) {
  const connection = useOutletContext().connection.data
  const load = useCallback(() => getStarHistory(id), [id])
  const { data, error, retry } = useApi(load)
  const days = data?.map((day) => ({ date: day.date, value: day.count }))
  const total = valueOn(days, marked)

  return (
    <ChartSection
      title={`Stars of ${name}`}
      note={total !== undefined && `${formatNumber(total)} on that day.`}
      kind="history"
      name="Stars"
      days={days}
      marked={marked}
      error={error}
      onRetry={retry}
      emptyText={dailyTiming(connection, 'Stars')}
    />
  )
}

function RepoViews({ id, name, marked, withSites }) {
  const connection = useOutletContext().connection.data
  const load = useCallback(() => getRepoTraffic(id, daysAgo(CHART_DAYS - 1)), [id])
  const { data, error, retry } = useApi(load)
  const days = data?.days.map((day) => ({ date: day.date, value: day.views }))
  const total = valueOn(days, marked)

  return (
    <>
      <ChartSection
        title={`Views of ${name}`}
        note={total !== undefined && `${formatNumber(total)} on that day.`}
        kind="traffic"
        name="Views"
        days={days}
        marked={marked}
        error={error}
        onRetry={retry}
        emptyText={trafficTiming(connection)}
      />
      {withSites && data?.referrers.length > 0 && <Referrers items={data.referrers} />}
    </>
  )
}

function People({ type, data, avatars, username }) {
  const others = data.amount - data.logins.length

  return (
    <section className="section card">
      <h2 className="section__title">{type === 'follow' ? 'New followers' : 'Who unfollowed'}</h2>
      <ul className="people">
        {data.logins.map((login) => (
          <li className="people__item" key={login}>
            <Avatar name={login} url={avatars[login]} />
            <strong className="people__name">{login}</strong>
            <ExternalLink href={profileUrl(login)}>
              GitHub profile<span className="visually-hidden"> of {login}</span>
            </ExternalLink>
          </li>
        ))}
      </ul>
      {others > 0 && (
        <p>
          And {formatNumber(others)} more.{' '}
          {username && type === 'follow' && (
            <ExternalLink href={`${profileUrl(username)}?tab=followers`}>
              See all followers on GitHub
            </ExternalLink>
          )}
        </p>
      )}
    </section>
  )
}

function SummaryChanges({ changes, avatars }) {
  return (
    <section className="section card">
      <h2 className="section__title">What changed</h2>
      <ul className="people">
      {changes.map((change) => (
        <li className="people__item" key={`${change.type} ${change.repo_id}`}>
          <ChangeMark type={change.type} logins={change.logins} avatars={avatars} />
          <span className="people__name">
            <ChangeText type={change.type} data={change} />
          </span>
          {change.repo_id && (
            <Link to={`/repos/${change.repo_id}`}>
              Open repo<span className="visually-hidden"> {change.repo}</span>
            </Link>
          )}
        </li>
      ))}
      </ul>
    </section>
  )
}

function goBack(navigate) {
  return (event) => {
    if (visitNumber() === 0 || event.ctrlKey || event.metaKey || event.shiftKey) return
    // Going back returns to the same place in the list.
    event.preventDefault()
    navigate(-1)
  }
}

function ChangeDetail({ item, username, onRead, onPhone }) {
  const { type, data, avatars } = item
  const marked = startOfUtcDay(Date.parse(item.created_at))
  const Title = onPhone ? 'h1' : 'h2'
  const title = useRef(null)
  const navigate = useNavigate()
  const aboutStars = Boolean(data.repo_id) && (type === 'star' || type === 'unstar')
  const aboutPeople = type === 'follow' || type === 'unfollow'

  useEffect(() => {
    // On a phone this replaces the list, which can be scrolled far down.
    if (onPhone) startAtTop()
  }, [onPhone])

  function markRead() {
    // The button goes away, so the focus needs a new place.
    title.current.focus()
    onRead(item.id)
  }

  return (
    <article className="detail">
      {onPhone && (
        <Link className="detail__back" to="/" onClick={goBack(navigate)}>
          <ArrowLeft size={18} /> Overview
        </Link>
      )}
      <ChangeMark type={type} logins={data.logins} avatars={avatars} size="large" />
      <header aria-live="polite">
        <Title className="detail__title" ref={title} tabIndex={-1}>
          <ChangeText type={type} data={data} />
        </Title>
        <p className="note">
          <time dateTime={item.created_at}>
            {formatDay(item.created_at)} at {formatTime(item.created_at)}
          </time>
        </p>
      </header>
      <div className="actions">
        {!item.read_at && (
          <button className="button" type="button" onClick={markRead}>
            Mark as read
          </button>
        )}
        {data.repo_id && (
          <Link className="button button--secondary" to={`/repos/${data.repo_id}`}>
            Open {data.repo}
          </Link>
        )}
        {type === 'more' && (
          <Link className="button button--secondary" to="/repos">
            See all repos
          </Link>
        )}
      </div>
      {aboutPeople && data.logins.length > 0 && (
        <People type={type} data={data} avatars={avatars} username={username} />
      )}
      {type === 'summary' && <SummaryChanges changes={data.changes} avatars={avatars} />}
      {aboutPeople && <FollowerHistory marked={marked} />}
      {aboutStars && <RepoStars id={data.repo_id} name={data.repo} marked={marked} />}
      {data.repo_id && (
        <RepoViews id={data.repo_id} name={data.repo} marked={marked} withSites={aboutStars} />
      )}
    </article>
  )
}

export default ChangeDetail
