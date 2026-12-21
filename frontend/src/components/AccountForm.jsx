import { useState } from 'react'
import { errorFor } from '../errorFor.js'
import { SERVER_ERROR } from '../useApi.js'

const COMMON_ERRORS = {
  403: 'Wrong password.',
  429: 'Too many attempts. Try again in 15 minutes.',
  503: 'The server is busy. Please try again in a moment.',
}

function AccountForm({ submitLabel, danger, errorText, onSubmit, onSuccess, onCancel, children }) {
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSending(true)
    try {
      const response = await onSubmit()
      if (response.ok || response.status === 401) onSuccess(response)
      else setError(await errorFor(response, { ...COMMON_ERRORS, ...errorText }, SERVER_ERROR))
    } catch {
      setError(SERVER_ERROR)
    } finally {
      setSending(false)
    }
  }

  return (
    <form className="form account-form" onSubmit={handleSubmit}>
      {children}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="actions">
        <button
          className={danger ? 'button button--danger' : 'button'}
          type="submit"
          disabled={sending}
        >
          {submitLabel}
        </button>
        {onCancel && (
          <button className="button button--secondary" type="button" onClick={onCancel}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export default AccountForm
