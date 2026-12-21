import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { resetPassword } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import Field from '../components/Field.jsx'

const ERROR_TEXT = {
  400: 'That code is wrong or has expired.',
  422: 'Enter a valid email, the 6-digit code and a password of 8 to 128 characters.',
  429: 'Too many attempts. Try again in 15 minutes.',
  503: 'The server is busy. Please try again in a moment.',
}

function ResetPassword() {
  const { state } = useLocation()
  const [email, setEmail] = useState(state?.email ?? '')
  const [code, setCode] = useState('')
  const [password, setPassword] = useState('')
  const navigate = useNavigate()

  return (
    <AuthForm
      title="Set a new password"
      notice={state?.notice}
      submitLabel="Save new password"
      errorText={ERROR_TEXT}
      onSubmit={() => resetPassword(email, code, password)}
      onSuccess={() =>
        navigate('/login', { state: { email, notice: 'Password changed. You can log in now.' } })
      }
      footer={
        <p className="card__text">
          No code?{' '}
          <Link to="/forgot-password" state={{ email }}>
            Request a new one
          </Link>
        </p>
      }
    >
      <Field label="Email" type="email" autoComplete="email" value={email} onChange={setEmail} />
      <Field
        label="Reset code"
        hint="6 digits, valid for 1 hour"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        pattern="[0-9]{6}"
        maxLength={6}
        value={code}
        onChange={setCode}
      />
      <Field
        label="New password"
        hint="At least 8 characters"
        type="password"
        autoComplete="new-password"
        minLength={8}
        maxLength={128}
        value={password}
        onChange={setPassword}
      />
    </AuthForm>
  )
}

export default ResetPassword
