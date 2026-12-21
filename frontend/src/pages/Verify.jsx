import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { resendCode, verifyEmail } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import Field from '../components/Field.jsx'

const ERROR_TEXT = {
  400: 'That code is wrong or has expired.',
  422: 'Enter a valid email and the 6-digit code.',
  429: 'Too many attempts. Try again in 15 minutes.',
}

const RESEND_TEXT = {
  202: 'If this account still needs confirming, a new code is on its way.',
  422: 'Enter your email first.',
  429: 'Too many codes requested. Try again in 15 minutes.',
  503: "We couldn't send the email. Please try again later.",
}

function Verify() {
  const { state } = useLocation()
  const [email, setEmail] = useState(state?.email ?? '')
  const [code, setCode] = useState('')
  const [notice, setNotice] = useState(state?.notice ?? '')
  const [resending, setResending] = useState(false)
  const navigate = useNavigate()

  async function handleResend() {
    setResending(true)
    try {
      const response = await resendCode(email)
      setNotice(RESEND_TEXT[response.status] ?? 'Something went wrong. Please try again.')
    } catch {
      setNotice("Can't reach the server. Please try again.")
    } finally {
      setResending(false)
    }
  }

  return (
    <AuthForm
      title="Confirm your email"
      notice={notice}
      submitLabel="Confirm"
      errorText={ERROR_TEXT}
      onSubmit={() => verifyEmail(email, code)}
      onSuccess={() =>
        navigate('/login', { state: { email, notice: 'Email confirmed. You can log in now.' } })
      }
      footer={
        <>
          <button
            className="button button--secondary"
            type="button"
            disabled={resending}
            onClick={handleResend}
          >
            Send a new code
          </button>
          <p className="card__text">
            Already confirmed? <Link to="/login">Log in</Link>
          </p>
        </>
      }
    >
      <Field label="Email" type="email" autoComplete="email" value={email} onChange={setEmail} />
      <Field
        label="Confirmation code"
        hint="6 digits, valid for 1 hour"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        maxLength={6}
        value={code}
        onChange={setCode}
      />
    </AuthForm>
  )
}

export default Verify
