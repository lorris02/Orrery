import { useState } from 'react'
import { useNavigate } from 'react-router'
import { deleteAccount } from '../api.js'
import { SERVER_ERROR } from '../useApi.js'
import Field from './Field.jsx'

const DELETE_ERROR = {
  403: 'Wrong password.',
  429: 'Too many attempts. Try again in 15 minutes.',
  503: 'The server is busy. Please try again in a moment.',
}

function DeleteAccount() {
  const [confirming, setConfirming] = useState(false)
  const [password, setPassword] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  function cancel() {
    setConfirming(false)
    setPassword('')
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setDeleting(true)
    try {
      const response = await deleteAccount(password)
      if (response.ok || response.status === 401) navigate('/login', { replace: true })
      else setError(DELETE_ERROR[response.status] ?? SERVER_ERROR)
    } catch {
      setError(SERVER_ERROR)
    } finally {
      setDeleting(false)
    }
  }

  return (
    <section className="card card--spaced">
      <h2 className="card__title">Delete account</h2>
      <p className="card__text">
        This deletes your account and all its data, including your saved history. It can&apos;t be
        undone. Encrypted backups keep a copy for up to 14 days. Nothing changes in your repos on
        GitHub.
      </p>
      {confirming ? (
        <form className="confirm" onSubmit={handleSubmit}>
          <Field
            label="Your password"
            type="password"
            autoComplete="current-password"
            maxLength={128}
            value={password}
            onChange={setPassword}
          />
          {error && (
            <p className="auth-form__error" role="alert">
              {error}
            </p>
          )}
          <button className="button button--danger" type="submit" disabled={deleting}>
            Delete my account
          </button>
          <button className="button button--secondary" type="button" onClick={cancel}>
            Cancel
          </button>
        </form>
      ) : (
        <button
          className="button button--secondary button--spaced"
          type="button"
          onClick={() => setConfirming(true)}
        >
          Delete account
        </button>
      )}
    </section>
  )
}

export default DeleteAccount
