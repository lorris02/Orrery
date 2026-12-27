import { useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { useOutletContext } from 'react-router'
import { changePassword, confirmEmailChange, requestEmailChange } from '../api.js'
import AccountForm from './AccountForm.jsx'
import CodeField from './CodeField.jsx'
import Field from './Field.jsx'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const EMAIL_ERROR = {
  409: 'That email is already used by an account.',
  422: 'Enter a valid email that isn’t your current one.',
  429: 'Too many attempts. Try again in an hour.',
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

function EmailSettings({ user }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [code, setCode] = useState('')
  const [codeSent, setCodeSent] = useState(false)
  const [notice, setNotice] = useState('')
  const section = useRef(null)

  const isCurrent = email.trim().toLowerCase() === user.data?.email.toLowerCase()

  function showForm(withCode) {
    flushSync(() => setCodeSent(withCode))
    // The button that was pressed is gone, so the focus needs a new place.
    section.current.querySelector('.field__input').focus()
  }

  function reset(text) {
    setEmail('')
    setPassword('')
    setCode('')
    setNotice(text)
    showForm(false)
  }

  function askForCode() {
    setPassword('')
    showForm(true)
    setNotice(`We sent a 6-digit code to ${email}. Your email changes once you enter it.`)
  }

  function finish() {
    reset('Your email is changed. Other devices are logged out.')
    user.reload()
  }

  return (
    <section className="section card" ref={section}>
      <h2 className="section__title">Email</h2>
      {user.data && (
        <p>
          You log in with <strong>{user.data.email}</strong>.
        </p>
      )}
      {!user.data && !user.error && <Loading what="your email" />}
      {user.error && !user.data && <LoadError what="Your email" onRetry={user.retry} />}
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
          <CodeField label="Code" value={code} onChange={setCode} />
        </AccountForm>
      ) : (
        <AccountForm
          key="email"
          username={user.data?.email}
          submitLabel="Send code"
          errorText={isCurrent ? { ...EMAIL_ERROR, 409: 'This is already your email.' } : EMAIL_ERROR}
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
      {!codeSent && (
        <button className="link-button" type="button" onClick={() => showForm(true)}>
          I already have a code
        </button>
      )}
    </section>
  )
}

function PasswordSettings({ user }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const [notice, setNotice] = useState('')

  function finish() {
    setCurrent('')
    setNext('')
    setNotice('Your password is changed. Other devices are logged out.')
  }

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
