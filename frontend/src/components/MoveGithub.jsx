import { useNavigate, useOutletContext } from 'react-router'
import { getOfferedMove, moveGithub } from '../api.js'
import { useApi } from '../useApi.js'
import AccountForm from './AccountForm.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'
import SavedHistory from './SavedHistory.jsx'

const EXPIRED = 'This took too long. Select “Connect GitHub” and sign in again.'

function MoveGithub({ children }) {
  const { connection, notifications, repos } = useOutletContext()
  const { data, error, retry } = useApi(getOfferedMove)
  const navigate = useNavigate()

  function finish() {
    connection.reload()
    notifications.reload()
    repos.reload()
    navigate('/?github=connected', { replace: true })
  }

  if (error === 'missing') {
    return (
      <>
        <p className="notice">{EXPIRED}</p>
        {children}
      </>
    )
  }
  if (error) return <LoadError what="The other account" onRetry={retry} />
  if (!data) return <Loading what="what is saved" size="list" />

  return (
    <div className="notice notice--action">
      <h3 className="notice__title">Move {data.username} to this account?</h3>
      <p>
        <strong>{data.username}</strong> is connected to another Orrery account. You just signed in
        to it on GitHub, so you can move it here with everything that’s saved:
      </p>
      <SavedHistory saved={data} />
      <p>The other account loses it, and its email address gets a message about the move.</p>
      <AccountForm
        submitLabel="Move it here"
        errorText={{ 404: EXPIRED }}
        onSubmit={moveGithub}
        onSuccess={finish}
        onCancel={() => navigate('/settings/github', { replace: true })}
      />
    </div>
  )
}

export default MoveGithub
