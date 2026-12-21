import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { requestPasswordReset } from '../api.js'
import AuthForm from '../components/AuthForm.jsx'
import Field from '../components/Field.jsx'

const ERROR_TEXT = {
  422: 'Enter a valid email.',
  429: 'Too many codes requested. Try again in 15 minutes.',
  503: 'We couldn’t send the email. Try again later.',
}

function ForgotPassword() {
  const { state } = useLocation()
  const [email, setEmail] = useState(state?.email ?? '')
  const navigate = useNavigate()

  return (
    <AuthForm
      title="Forgot your password?"
      submitLabel="Email me a code"
      errorText={ERROR_TEXT}
      onSubmit={() => requestPasswordReset(email)}
      onSuccess={() =>
        navigate('/reset-password', {
          state: { email, notice: `If ${email} has an account, a reset code is on its way.` },
        })
      }
      footer={
        <p>
          Remembered it? <Link to="/login">Log in</Link>
        </p>
      }
    >
      <Field
        label="Email"
        hint="We’ll email you a 6-digit code."
        type="email"
        autoComplete="email"
        value={email}
        onChange={setEmail}
      />
    </AuthForm>
  )
}

export default ForgotPassword
