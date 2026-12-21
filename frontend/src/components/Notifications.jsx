import { Fragment, useCallback, useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router'
import { getNotifications, markNotificationRead } from '../api.js'
import { SERVER_ERROR, useApi } from '../useApi.js'

const PAGE_SIZE = 20
const MAX_SHOWN = 500
const REFRESH_MS = 15 * 60 * 1000

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

function GithubProfile({ login }) {
  return <a href={`https://github.com/${encodeURIComponent(login)}`}>{login}</a>
}

function People({ logins, amount }) {
  if (logins.length === 0) return amount === 1 ? '1 person' : `${amount} people`
  const others = amount - logins.length
  const parts = logins.map((login) => <GithubProfile key={login} login={login} />)
  if (others > 0) parts.push(others === 1 ? '1 other' : `${others} others`)
  return parts.map((part, index) => {
    let separator = ''
    if (index > 0) separator = index === parts.length - 1 ? ' and ' : ', '
    return (
      <Fragment key={index}>
        {separator}
        {part}
      </Fragment>
    )
  })
}

function Message({ type, data }) {
  if (type === 'summary') {
    return 'Your daily summary'
  }
  if (type === 'more') {
    return `${data.amount} more ${data.amount === 1 ? 'change' : 'changes'} in your repos`
  }
  if (type === 'follow' || type === 'unfollow') {
    return (
      <>
        <People logins={data.logins} amount={data.amount} /> {type}ed you
      </>
    )
  }
  const things = `${type === 'fork' ? 'fork' : 'star'}${data.amount === 1 ? '' : 's'}`
  return (
    <>
      <Link to={`/repos/${data.repo_id}`}>{data.repo}</Link>{' '}
      {type === 'unstar' ? `lost ${data.amount} ${things}` : `got ${data.amount} new ${things}`}
    </>
  )
}

function Notifications() {
  const [limit, setLimit] = useState(PAGE_SIZE)
  const load = useCallback(() => getNotifications(limit), [limit])
  const { data, error, reload } = useApi(load)
  const [readError, setReadError] = useState('')
  const { key } = useLocation()

  useEffect(() => {
    reload()
    const reloadIfVisible = () => {
      if (!document.hidden) reload()
    }
    const timer = setInterval(reloadIfVisible, REFRESH_MS)
    document.addEventListener('visibilitychange', reloadIfVisible)
    return () => {
      clearInterval(timer)
      document.removeEventListener('visibilitychange', reloadIfVisible)
    }
  }, [key, reload])

  async function handleRead(id) {
    setReadError('')
    try {
      const response = await markNotificationRead(id)
      if (!response.ok) setReadError(SERVER_ERROR)
      reload()
    } catch {
      setReadError(SERVER_ERROR)
    }
  }

  return (
    <aside className="card notifications" aria-labelledby="notifications-title">
      <h2 className="card__title" id="notifications-title">
        Notifications
      </h2>
      {(error || readError) && (
        <p className="card__notice" role="alert">
          {error || readError}
        </p>
      )}
      {!data && !error && <p className="card__text">Loading…</p>}
      {data && (
        <p className="notifications__count" role="status">
          {data.unread_count} unread
        </p>
      )}
      {data?.notifications.length === 0 && (
        <p className="card__text">New followers, stars and forks will show up here.</p>
      )}
      {data?.notifications.length > 0 && (
        <ul className="notifications__list">
          {data.notifications.map((item) => (
            <li
              className={
                item.read_at
                  ? 'notifications__item'
                  : 'notifications__item notifications__item--unread'
              }
              key={item.id}
            >
              <p className="notifications__message">
                <Message type={item.type} data={item.data} />
              </p>
              {item.type === 'summary' && (
                <ul className="notifications__changes">
                  {item.data.changes.map((change, index) => (
                    <li key={index}>
                      <Message type={change.type} data={change} />
                    </li>
                  ))}
                </ul>
              )}
              <div className="notifications__meta">
                <time dateTime={item.created_at}>
                  {dateFormat.format(new Date(item.created_at))}
                </time>
                {!item.read_at && (
                  <button
                    className="notifications__read"
                    type="button"
                    onClick={() => handleRead(item.id)}
                  >
                    Mark as read
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
      {data?.has_more && limit < MAX_SHOWN && (
        <button
          className="button button--secondary button--spaced"
          type="button"
          onClick={() => setLimit((current) => current + PAGE_SIZE)}
        >
          Show older
        </button>
      )}
    </aside>
  )
}

export default Notifications
