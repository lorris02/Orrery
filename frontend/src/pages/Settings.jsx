import { Link, useSearchParams } from 'react-router'
import { API_URL, getGithubConnection } from '../api.js'
import { useApi } from '../useApi.js'

const RESULT_TEXT = {
  connected: 'GitHub is connected. Your repos are being imported.',
  cancelled: 'Connecting GitHub was cancelled.',
  failed: "GitHub couldn't be connected. Please try again.",
  taken: 'That GitHub account is already connected to another user.',
}

function Settings() {
  const { data: connection, error } = useApi(getGithubConnection)
  const [searchParams] = useSearchParams()
  const result = RESULT_TEXT[searchParams.get('github')]

  return (
    <section className="card">
      <h2 className="card__title">Settings</h2>
      {result && (
        <p className="card__notice" role="status">
          {result}
        </p>
      )}
      {error && (
        <p className="card__notice" role="alert">
          {error}
        </p>
      )}
      <h3 className="card__subtitle">GitHub account</h3>
      {!connection && !error && <p className="card__notice">Loading…</p>}
      {connection?.username && (
        <>
          <p className="card__notice">Connected as {connection.username}</p>
          <a className="button button--secondary" href={`${API_URL}/github/connect`}>
            Reconnect GitHub
          </a>
        </>
      )}
      {connection && !connection.username && (
        <>
          <p className="card__notice">
            Connect GitHub to track your followers, stars and traffic. The app only asks for
            read-only access.
          </p>
          <a className="button" href={`${API_URL}/github/connect`}>
            Connect GitHub
          </a>
        </>
      )}
      <div className="card__footer">
        <p className="card__text">
          <Link to="/repos">Your repos</Link>
        </p>
        <p className="card__text">
          <Link to="/">Back to your account</Link>
        </p>
      </div>
    </section>
  )
}

export default Settings
