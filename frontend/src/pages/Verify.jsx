import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { resendCode, verifyEmail } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import CodeField from '../components/CodeField.jsx'
import Field from '../components/Field.jsx'
import { GENERAL_ERROR } from '../useApi.js'

const ERROR_TEXT = {
  400: 'That code is wrong or has expired.',
  422: 'Enter a valid email and the 6-digit code.',
  429: 'Too many attempts. Try again in 15 minutes.',
}

const RESEND_TEXT = {
  202: 'If this account still needs confirming, a new code is on its way.',
  422: 'Enter your email first.',
  429: 'Too many codes requested. Try again in an hour.',
  503: 'We couldn’t send the email. Try again later.',
}

function Verify() {
  const { state } = useLocation()
  const [email, setEmail] = useState(state?.email ?? '')
  const [code, setCode] = useState('')
  const [notice, setNotice] = useState(state?.notice ?? '')
  const [resending, setResending] = useState(false)
  const navigate = useNavigate()

  async function handleResend() {
    if (resending) return
    setResending(true)
    // The same answer twice would otherwise look like nothing happened.
    setNotice('')
    try {
      const response = await resendCode(email)
      setNotice(RESEND_TEXT[response.status] ?? GENERAL_ERROR)
    } catch {
      setNotice(GENERAL_ERROR)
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
            aria-disabled={resending}
            onClick={handleResend}
          >
            Send a new code
          </button>
          <p>
            Already confirmed? <Link to="/login">Log in</Link>
          </p>
        </>
      }
    >
      <Field label="Email" type="email" autoComplete="email" value={email} onChange={setEmail} />
      <CodeField label="Confirmation code" value={code} onChange={setCode} />
    </AuthForm>
  )
}

export default Verify
