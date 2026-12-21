import { useState } from 'react'

function AuthForm({ title, notice, submitLabel, errorText, onSubmit, onSuccess, footer, children }) {
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSending(true)
    try {
      const response = await onSubmit()
      if (response.ok) {
        onSuccess()
      } else {
        setError(errorText[response.status] ?? 'Something went wrong. Please try again.')
      }
    } catch {
      setError("Can't reach the server. Please try again.")
    } finally {
      setSending(false)
    }
  }

  return (
    <section className="card">
      <h2 className="card__title">{title}</h2>
      <p className="card__notice" role="status">
        {notice}
      </p>
      <form className="auth-form" onSubmit={handleSubmit}>
        {children}
        {error && (
          <p className="auth-form__error" role="alert">
            {error}
          </p>
        )}
        <button className="button" type="submit" disabled={sending}>
          {submitLabel}
        </button>
      </form>
      <div className="card__footer">{footer}</div>
    </section>
  )
}

export default AuthForm
