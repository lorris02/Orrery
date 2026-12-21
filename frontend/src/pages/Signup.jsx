import { useState } from 'react'
import { signUp } from '../api.js'

const ERROR_TEXT = {
  409: 'An account with this email already exists.',
  422: 'Enter a valid email and a password of 8 to 128 characters.',
  503: "We couldn't send the confirmation email. Please try again later.",
}

function Signup() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [createdEmail, setCreatedEmail] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSending(true)
    try {
      const response = await signUp(email, password)
      if (response.ok) {
        const user = await response.json()
        setPassword('')
        setCreatedEmail(user.email)
      } else {
        setError(ERROR_TEXT[response.status] ?? 'Something went wrong. Please try again.')
      }
    } catch {
      setError("Can't reach the server. Please try again.")
    } finally {
      setSending(false)
    }
  }

  if (createdEmail) {
    return (
      <section className="signup" role="status">
        <h2 className="signup__title">Check your email</h2>
        <p className="signup__text">We sent a 6-digit confirmation code to {createdEmail}.</p>
      </section>
    )
  }

  return (
    <section className="signup" aria-labelledby="signup-title">
      <h2 className="signup__title" id="signup-title">
        Create your account
      </h2>
      <form className="signup__form" onSubmit={handleSubmit}>
        <div className="signup__field">
          <label className="signup__label" htmlFor="signup-email">
            Email
          </label>
          <input
            className="signup__input"
            id="signup-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </div>
        <div className="signup__field">
          <label className="signup__label" htmlFor="signup-password">
            Password
          </label>
          <input
            className="signup__input"
            id="signup-password"
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            maxLength={128}
            aria-describedby="signup-password-hint"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
          <p className="signup__hint" id="signup-password-hint">
            At least 8 characters
          </p>
        </div>
        {error && (
          <p className="signup__error" role="alert">
            {error}
          </p>
        )}
        <button className="signup__button" type="submit" disabled={sending}>
          {sending ? 'Signing up…' : 'Sign up'}
        </button>
      </form>
    </section>
  )
}

export default Signup
