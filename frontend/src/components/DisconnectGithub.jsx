import { useNavigate, useOutletContext } from 'react-router'
import { disconnectGithub } from '../api.js'
import { useConfirming } from '../useConfirming.js'
import AccountForm from './AccountForm.jsx'

function DisconnectGithub() {
  const { connection, notifications, repos } = useOutletContext()
  const { section, confirming, ask, cancel } = useConfirming()
  const navigate = useNavigate()
  const username = connection.data?.username

  function finish() {
    connection.reload()
    notifications.reload()
    repos.reload()
    navigate('/settings/github?github=disconnected', { replace: true })
  }

  if (!username) return null

  return (
    <section className="section card" ref={section}>
      <h2 className="section__title">Disconnect GitHub</h2>
      <p>
        This deletes the imported repos and the whole saved history of <strong>{username}</strong>{' '}
        from Orrery. It can’t be undone. Encrypted backups keep a copy for up to 14 days. Nothing
        changes in your repos on GitHub.
      </p>
      {confirming ? (
        <AccountForm
          submitLabel="Disconnect and delete"
          danger
          onSubmit={disconnectGithub}
          onSuccess={finish}
          onCancel={cancel}
        />
      ) : (
        <button className="button button--danger" type="button" onClick={ask}>
          Disconnect GitHub
        </button>
      )}
    </section>
  )
}

export default DisconnectGithub
