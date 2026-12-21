import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router'
import { disconnectGithub } from '../api.js'
import AccountForm from './AccountForm.jsx'

function DisconnectGithub() {
  const { connection, notifications, repos } = useOutletContext()
  const [confirming, setConfirming] = useState(false)
  const navigate = useNavigate()
  const username = connection.data?.username

  function finish(response) {
    if (response.status === 401) {
      navigate('/login', { replace: true })
      return
    }
    connection.reload()
    notifications.reload()
    repos.reload()
    navigate('/settings/github?github=disconnected', { replace: true })
  }

  if (!username) return null

  return (
    <section className="danger">
      <h2 className="section__title">Disconnect GitHub</h2>
      <p>
        This deletes the imported repos and the whole saved history of <strong>{username}</strong>{' '}
        from this app. It can&apos;t be undone. Nothing changes in your repos on GitHub.
      </p>
      {confirming ? (
        <AccountForm
          submitLabel="Yes, disconnect and delete"
          danger
          onSubmit={disconnectGithub}
          onSuccess={finish}
          onCancel={() => setConfirming(false)}
        />
      ) : (
        <button className="button button--danger" type="button" onClick={() => setConfirming(true)}>
          Disconnect GitHub
        </button>
      )}
    </section>
  )
}

export default DisconnectGithub
