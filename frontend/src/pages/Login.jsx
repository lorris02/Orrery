import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { logIn } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import Field from '../components/Field.jsx'
import { setSession } from '../session.js'

const ERROR_TEXT = {
  401: 'Wrong email or password.',
  403: 'Confirm your email before logging in.',
  422: 'Enter a valid email and password.',
  429: 'Too many attempts. Try again in 15 minutes.',
  503: 'The server is busy. Please try again in a moment.',
}

function Login() {
  const { state } = useLocation()
  const [email, setEmail] = useState(state?.email ?? '')
  const [password, setPassword] = useState('')
  const navigate = useNavigate()

  useEffect(() => setSession(false), [])

  return (
    <AuthForm
      title="Log in"
      notice={state?.notice}
      submitLabel="Log in"
      errorText={ERROR_TEXT}
      onSubmit={() => logIn(email, password)}
      onSuccess={() => {
        setSession(true)
        navigate('/', { replace: true })
      }}
      footer={
        <>
          <p>
            <Link to="/forgot-password" state={{ email }}>
              Forgot your password?
            </Link>
          </p>
          <p>
            New here? <Link to="/signup">Create an account</Link>
          </p>
          <p>
            Need to confirm your email?{' '}
            <Link to="/verify" state={{ email }}>
              Enter your code
            </Link>
          </p>
        </>
      }
    >
      <Field label="Email" type="email" autoComplete="email" value={email} onChange={setEmail} />
      <Field
        label="Password"
        type="password"
        autoComplete="current-password"
        maxLength={128}
        value={password}
        onChange={setPassword}
      />
    </AuthForm>
  )
}

export default Login
