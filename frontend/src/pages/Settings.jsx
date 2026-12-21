import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { API_URL, disconnectGithub, getCurrentUser, getGithubConnection } from '../api.js'
import AlertSettings from '../components/AlertSettings.jsx'
import DeleteAccount from '../components/DeleteAccount.jsx'
import LoadError from '../components/LoadError.jsx'
import Loading from '../components/Loading.jsx'
import { SERVER_ERROR, useApi } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'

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

const SECTIONS = [
  ['github', 'GitHub'],
  ['alerts', 'Alerts'],
  ['account', 'Account'],
]

function GithubSettings() {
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
    <section className="settings__section" id="github" aria-labelledby="github-title">
      <h2 className="section__title" id="github-title">
        GitHub account
      </h2>
      <div role="status">{result && <p className="notice">{result}</p>}</div>
      {error && !connection && <LoadError what="Your GitHub account" onRetry={reload} />}
      {!connection && !error && <Loading what="your GitHub account" />}
      {connection?.username && (
        <>
          <p>
            {connection.needs_reconnect
              ? `GitHub Tracker no longer has access to ${connection.username}, so tracking has stopped. Your saved history is still here.`
              : `Connected as ${connection.username}`}
          </p>
          {TRACKING_TEXT[connection.follower_tracking] && (
            <p className="note">{TRACKING_TEXT[connection.follower_tracking]}</p>
          )}
          {disconnectError && (
            <p className="error" role="alert">
              {disconnectError}
            </p>
          )}
          {confirming ? (
            <>
              <p role="status">
                This deletes your imported repos and all GitHub data from this app. Nothing changes
                in your repos on GitHub.
              </p>
              <div className="actions">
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
            </>
          ) : (
            <div className="actions">
              <a
                className={connection.needs_reconnect ? 'button' : 'button button--secondary'}
                href={`${API_URL}/github/connect`}
              >
                Reconnect GitHub
              </a>
              <button
                className="button button--secondary"
                type="button"
                onClick={() => setConfirming(true)}
              >
                Disconnect
              </button>
            </div>
          )}
        </>
      )}
      {connection && !connection.username && (
        <>
          <p>
            Connect GitHub to track your followers, stars and traffic. The app only asks for
            read-only access.
          </p>
          <a className="button" href={`${API_URL}/github/connect`}>
            Connect GitHub
          </a>
        </>
      )}
    </section>
  )
}

function Settings() {
  const { data: user } = useApi(getCurrentUser)
  usePageTitle('Settings')

  return (
    <>
      <h1 className="page__title">Settings</h1>
      <div className="settings">
        <nav className="settings__nav" aria-label="Settings sections">
          {SECTIONS.map(([id, label]) => (
            <a className="settings__link" key={id} href={`#${id}`}>
              {label}
            </a>
          ))}
        </nav>
        <div className="settings__main">
          <GithubSettings />
          <AlertSettings />
          <section className="settings__section" id="account" aria-labelledby="account-title">
            <h2 className="section__title" id="account-title">
              Account
            </h2>
            {user && <p>Logged in as {user.email}</p>}
            <DeleteAccount />
          </section>
        </div>
      </div>
    </>
  )
}

export default Settings
