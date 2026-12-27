import { useId, useState } from 'react'
import { errorFor } from '../errorFor.js'
import { GENERAL_ERROR } from '../useApi.js'
import { usePageTitle } from '../usePageTitle.js'
import BusyButton from './BusyButton.jsx'

function AuthForm({ title, notice, submitLabel, errorText, onSubmit, onSuccess, footer, children }) {
  const noticeId = useId()
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [lastNotice, setLastNotice] = useState(notice)
  usePageTitle(title)

  if (notice !== lastNotice) {
    // A new message, such as "code sent", replaces the old error.
    setLastNotice(notice)
    setError('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSending(true)
    try {
      const response = await onSubmit()
      if (response.ok) {
        onSuccess()
      } else {
        setError(await errorFor(response, errorText, GENERAL_ERROR))
      }
    } catch {
      setError(GENERAL_ERROR)
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="auth-form">
      <h1 className="page__title" aria-describedby={notice ? noticeId : undefined}>
        {title}
      </h1>
      <div role="status" id={noticeId}>
        {notice && <p className="notice">{notice}</p>}
      </div>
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
      <div className="auth-form__footer">{footer}</div>
    </div>
  )
}

export default AuthForm
