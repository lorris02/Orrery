import { useState } from 'react'
import { Link, useNavigate } from 'react-router'
import { signUp } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import Field from '../components/Field.jsx'

const ERROR_TEXT = {
  409: 'An account with this email already exists.',
  422: 'Enter a valid email and a password of 8 to 128 characters.',
  429: 'Too many sign-ups from your network. Try again in an hour.',
  503: "We couldn't send the confirmation email. Please try again later.",
}

function Signup() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const navigate = useNavigate()

  return (
    <AuthForm
      title="Create your account"
      submitLabel="Sign up"
      errorText={ERROR_TEXT}
      onSubmit={() => signUp(email, password)}
      onSuccess={() =>
        navigate('/verify', {
          state: { email, notice: `We sent a 6-digit confirmation code to ${email}.` },
        })
      }
      footer={
        <p className="card__text">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      }
    >
      <Field label="Email" type="email" autoComplete="email" value={email} onChange={setEmail} />
      <Field
        label="Password"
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

export default Signup
