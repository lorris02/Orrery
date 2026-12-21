import { Fragment } from 'react'
import { Link } from 'react-router'
import { formatMoment } from '../format.js'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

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

function Item({ item, onRead }) {
  return (
    <li className="feed__item">
      <p className="feed__message">
        {!item.read_at && <span className="badge">New</span>}
        <Message type={item.type} data={item.data} />
      </p>
      {item.type === 'summary' && (
        <ul className="feed__changes">
          {item.data.changes.map((change, index) => (
            <li key={index}>
              <Message type={change.type} data={change} />
            </li>
          ))}
        </ul>
      )}
      <div className="feed__meta">
        <time dateTime={item.created_at}>{formatMoment(item.created_at)}</time>
        {!item.read_at && (
          <button className="link-button" type="button" onClick={() => onRead(item.id)}>
            Mark as read
          </button>
        )}
      </div>
    </li>
  )
}

function Notifications({ data, error, reload, readError, markRead, canShowMore, showMore }) {
  return (
    <aside className="overview__side" aria-labelledby="notifications-title">
      <header className="section__header">
        <h2 className="section__title" id="notifications-title">
          Notifications
        </h2>
        {data && (
          <p className="note" role="status">
            {data.unread_count} unread
          </p>
        )}
      </header>
      {readError && (
        <p className="error" role="alert">
          {readError}
        </p>
      )}
      {error && !data && <LoadError what="Your notifications" onRetry={reload} />}
      {!data && !error && <Loading what="notifications" size="list" />}
      {data?.notifications.length === 0 && (
        <p className="section__empty">New followers, stars and forks will show up here.</p>
      )}
      {data?.notifications.length > 0 && (
        <ul className="feed">
          {data.notifications.map((item) => (
            <Item key={item.id} item={item} onRead={markRead} />
          ))}
        </ul>
      )}
      {canShowMore && (
        <button className="button button--secondary" type="button" onClick={showMore}>
          Show older
        </button>
      )}
    </aside>
  )
}

export default Notifications
