import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router'
import { changePassword, confirmEmailChange, requestEmailChange } from '../api.js'
import AccountForm from './AccountForm.jsx'
import Field from './Field.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const EMAIL_ERROR = {
  409: 'That email is already used by an account.',
  422: 'Enter a valid email that isn’t your current one.',
  503: 'We couldn’t send the email. Try again later.',
}

const CODE_ERROR = {
  400: 'That code is wrong or has expired.',
  409: 'That email is already used by an account.',
  422: 'Enter the 6-digit code.',
}

const PASSWORD_ERROR = {
  403: 'Your current password is wrong.',
  422: 'Use a new password of 12 to 128 characters.',
}

function useLogInAgain() {
  const navigate = useNavigate()
  return (response, next) => {
    if (response.status === 401) navigate('/login', { replace: true })
    else next()
  }
}

function EmailSettings({ user }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [notice, setNotice] = useState('')
  const orLogIn = useLogInAgain()

  function reset(text) {
    setEmail('')
    setPassword('')
    setCode('')
    setCodeSent(false)
    setNotice(text)
  }

  const askForCode = (response) =>
    orLogIn(response, () => {
      setPassword('')
      setCodeSent(true)
      setNotice(`We sent a 6-digit code to ${email}. Your email changes once you enter it.`)
    })
  const finish = (response) =>
    orLogIn(response, () => {
      reset(`Your email is now ${email}. Other devices are logged out.`)
      user.reload()
    })

  return (
    <section className="section card">
      <h2 className="section__title">Email</h2>
      {user.data && (
        <p>
          You log in with <strong>{user.data.email}</strong>.
        </p>
      )}
      {!user.data && !user.error && <Loading what="your email" />}
      {user.error && !user.data && <LoadError what="Your email" onRetry={user.reload} />}
      <div role="status">{notice && <p className="notice">{notice}</p>}</div>
      {codeSent ? (
        <AccountForm
          key="code"
          submitLabel="Confirm new email"
          errorText={CODE_ERROR}
          onSubmit={() => confirmEmailChange(code)}
          onSuccess={finish}
          onCancel={() => reset('')}
        >
          <Field
            label="Code"
            hint="6 digits, valid for 1 hour"
            type="text"
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="[0-9]{6}"
            maxLength={6}
            value={code}
            onChange={setCode}
          />
        </AccountForm>
      ) : (
        <AccountForm
          key="email"
          username={user.data?.email}
          submitLabel="Send code"
          errorText={EMAIL_ERROR}
          onSubmit={() => requestEmailChange(email, password)}
          onSuccess={askForCode}
        >
          <Field
            label="New email"
            type="email"
            name="new-email"
            autoComplete="off"
            value={email}
            onChange={setEmail}
          />
          <Field
            label="Your password"
            type="password"
            autoComplete="current-password"
            maxLength={128}
            value={password}
            onChange={setPassword}
          />
        </AccountForm>
      )}
    </section>
  )
}

function PasswordSettings({ user }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [notice, setNotice] = useState('')
  const orLogIn = useLogInAgain()

  const finish = (response) =>
    orLogIn(response, () => {
      setCurrent('')
      setNext('')
      setNotice('Your password is changed. Other devices are logged out.')
    })

  return (
    <section className="section card">
      <h2 className="section__title">Password</h2>
      <div role="status">{notice && <p className="notice">{notice}</p>}</div>
      <AccountForm
        username={user.data?.email}
        submitLabel="Change password"
        errorText={PASSWORD_ERROR}
        onSubmit={() => changePassword(current, next)}
        onSuccess={finish}
      >
        <Field
          label="Current password"
          type="password"
          autoComplete="current-password"
          maxLength={128}
          value={current}
          onChange={setCurrent}
        />
        <Field
          label="New password"
          hint="At least 12 characters"
          type="password"
          autoComplete="new-password"
          minLength={12}
          maxLength={128}
          value={next}
          onChange={setNext}
        />
      </AccountForm>
    </section>
  )
}

function AccountSettings() {
  const { user } = useOutletContext()

  return (
    <>
      <EmailSettings user={user} />
      <PasswordSettings user={user} />
    </>
  )
}

export default AccountSettings
