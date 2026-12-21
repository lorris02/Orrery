import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router'
import { API_URL, getGithubConnection } from '../api.js'

const SERVER_ERROR = "Can't reach the server. Please try again."

const RESULT_TEXT = {
  connected: 'GitHub is connected.',
  cancelled: 'Connecting GitHub was cancelled.',
  failed: "GitHub couldn't be connected. Please try again.",
  taken: 'That GitHub account is already connected to another user.',
}

function Settings() {
  const [connection, setConnection] = useState(null)
  const [error, setError] = useState('')
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const result = RESULT_TEXT[searchParams.get('github')]

  useEffect(() => {
    let active = true

    async function loadConnection() {
      try {
        const response = await getGithubConnection()
        const body = response.ok ? await response.json() : null
        if (!active) return
        if (body) setConnection(body)
        else if (response.status === 401) navigate('/login', { replace: true })
        else setError(SERVER_ERROR)
      } catch {
        if (active) setError(SERVER_ERROR)
      }
    }

    loadConnection()
    return () => {
      active = false
    }
  }, [navigate])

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
      {connection?.username && <p className="card__notice">Connected as {connection.username}</p>}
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
          <Link to="/">Back to your account</Link>
        </p>
      </div>
    </section>
  )
}

export default Settings
