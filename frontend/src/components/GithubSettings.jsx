import { Link, useOutletContext, useSearchParams } from 'react-router'
import { API_URL } from '../api.js'
import Avatar from './Avatar.jsx'
import InstallApp from './InstallApp.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'
import MoveGithub from './MoveGithub.jsx'

const RESULT_TEXT = {
  disconnected: 'GitHub is disconnected and its data is deleted.',
  cancelled: 'Connecting GitHub was canceled.',
  failed: 'GitHub couldn’t be connected. Try again.',
  different:
    'That’s a different GitHub account. To switch, disconnect the current one first. This deletes its saved data.',
}

const TRACKING_TEXT = {
  daily:
    'You have more than 5,000 followers, so new and lost followers are checked once a day. The total is updated every hour.',
  count:
    'You have more than 50,000 followers, so only the total is tracked, without names. It’s updated every hour.',
}

function Connected({ connection }) {
  const { username, name, avatar_url: avatarUrl, needs_reconnect: stopped } = connection

  return (
    <>
      <div className="people__item">
        <Avatar key={avatarUrl} name={name ?? username} url={avatarUrl} />
        <p className="people__name">
          <strong>{name ?? username}</strong>
          <br />@{username}
        </p>
      </div>
      <p>
        {stopped
          ? 'Orrery no longer has access to this account, so tracking has stopped. Your saved history is still here.'
          : 'Orrery reads this account every hour. It can’t change anything in it.'}
      </p>
      {TRACKING_TEXT[connection.follower_tracking] && (
        <p className="note">{TRACKING_TEXT[connection.follower_tracking]}</p>
      )}
      {connection.app_installed === false && !stopped && <InstallApp />}
      <a
        className={stopped ? 'button' : 'button button--secondary'}
        href={`${API_URL}/github/connect`}
      >
        Reconnect GitHub
      </a>
      <p className="settings__aside">
        To remove this account and its data, go to the{' '}
        <Link to="/settings/danger">danger zone</Link>.
      </p>
    </>
  )
}

function Connect() {
  return (
    <>
      <p>
        Connect GitHub to track your followers, stars, and traffic. The app only asks for read-only
        access.
      </p>
      <a className="button" href={`${API_URL}/github/connect`}>
        Connect GitHub
      </a>
    </>
  )
}

function GithubSettings() {
  const { connection } = useOutletContext()
  const { data, error, retry } = connection
  const [searchParams] = useSearchParams()
  const answer = searchParams.get('github')
  const result = RESULT_TEXT[answer]

  return (
    <section className="section card">
      <h2 className="section__title">Connected GitHub</h2>
      <div role="status">{result && <p className="notice">{result}</p>}</div>
      {error && !data && <LoadError what="Your GitHub account" onRetry={retry} />}
      {!data && !error && <Loading what="your GitHub account" size="list" />}
      {data?.username && <Connected connection={data} />}
      {data &&
        !data.username &&
        (answer === 'taken' ? (
          <MoveGithub>
            <Connect />
          </MoveGithub>
        ) : (
          <Connect />
        ))}
    </section>
  )
}

export default GithubSettings
