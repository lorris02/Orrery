import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { API_URL, disconnectGithub, getGithubConnection } from '../api.js'
import AlertSettings from '../components/AlertSettings.jsx'
import DeleteAccount from '../components/DeleteAccount.jsx'
import { SERVER_ERROR, useApi } from '../useApi.js'

const RESULT_TEXT = {
  connected: 'GitHub is connected. Your repos are being imported.',
  disconnected: 'GitHub is disconnected and its data is deleted.',
  cancelled: 'Connecting GitHub was cancelled.',
  failed: "GitHub couldn't be connected. Please try again.",
  taken: 'That GitHub account is already connected to another user.',
  different:
    'That is a different GitHub account. To switch, disconnect the current one first. This deletes its saved data.',
}

const TRACKING_TEXT = {
  daily:
    'You have more than 5,000 followers, so new and lost followers are checked once a day. The total is updated every hour.',
  count:
    'You have more than 50,000 followers, so only the total is tracked, without names. It is updated every hour.',
}

function Settings() {
  const { data: connection, error, reload } = useApi(getGithubConnection)
  const [searchParams, setSearchParams] = useSearchParams()
  const [confirming, setConfirming] = useState(false)
  const [disconnecting, setDisconnecting] = useState(false)
  const [disconnectError, setDisconnectError] = useState('')
  const result = RESULT_TEXT[searchParams.get('github')]

  async function handleDisconnect() {
    setDisconnectError('')
    setDisconnecting(true)
    try {
      const response = await disconnectGithub()
      if (response.ok) {
        setConfirming(false)
        setSearchParams({ github: 'disconnected' }, { replace: true })
        reload()
      } else {
        setDisconnectError(SERVER_ERROR)
      }
    } catch {
      setDisconnectError(SERVER_ERROR)
    } finally {
      setDisconnecting(false)
    }
  }

  return (
    <div>
      <section className="card">
        <h2 className="card__title">Settings</h2>
        {result && (
          <p className="card__notice" role="status">
            {result}
          </p>
        )}
        {(error || disconnectError) && (
          <p className="card__notice" role="alert">
            {error || disconnectError}
          </p>
        )}
        <h3 className="card__subtitle">GitHub account</h3>
        {!connection && !error && <p className="card__notice">Loading…</p>}
        {connection?.username && (
          <>
            <p className="card__notice">
              {connection.needs_reconnect
                ? `GitHub Tracker no longer has access to ${connection.username}, so tracking has stopped. Your saved history is still here.`
                : `Connected as ${connection.username}`}
            </p>
            {TRACKING_TEXT[connection.follower_tracking] && (
              <p className="card__text">{TRACKING_TEXT[connection.follower_tracking]}</p>
            )}
            <a
              className={connection.needs_reconnect ? 'button' : 'button button--secondary'}
              href={`${API_URL}/github/connect`}
            >
              Reconnect GitHub
            </a>
            {confirming ? (
              <div className="confirm">
                <p className="card__text">
                  This deletes your imported repos and all GitHub data from this app. Nothing changes
                  in your repos on GitHub.
                </p>
                <button
                  className="button button--danger"
                  type="button"
                  disabled={disconnecting}
                  onClick={handleDisconnect}
                >
                  Yes, disconnect
                </button>
                <button
                  className="button button--secondary"
                  type="button"
                  onClick={() => setConfirming(false)}
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                className="button button--secondary button--spaced"
                type="button"
                onClick={() => setConfirming(true)}
              >
                Disconnect GitHub
              </button>
            )}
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
      <AlertSettings />
      <DeleteAccount />
    </div>
  )
}

export default Settings
