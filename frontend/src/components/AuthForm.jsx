import { useState } from 'react'
import { errorFor } from '../errorFor.js'
import { SERVER_ERROR } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'
import BusyButton from './BusyButton.jsx'
import SlowNotice from './SlowNotice.jsx'

function AuthForm({ title, notice, submitLabel, errorText, onSubmit, onSuccess, footer, children }) {
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  usePageTitle(title)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSending(true)
    try {
      const response = await onSubmit()
      if (response.ok) {
        onSuccess()
      } else {
        setError(
          await errorFor(response, errorText, 'Something went wrong. Try again.'),
        )
      }
    } catch {
      setError(SERVER_ERROR)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="auth-form">
      <h1 className="page__title">{title}</h1>
      <div role="status">{notice && <p className="notice">{notice}</p>}</div>
      <form className="form" onSubmit={handleSubmit}>
        {children}
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <BusyButton type="submit" busy={sending} failed={error !== ''}>
          {submitLabel}
        </BusyButton>
      </form>
      <SlowNotice waiting={sending} />
      <div className="auth-form__footer">{footer}</div>
    </div>
  )
}

export default AuthForm
