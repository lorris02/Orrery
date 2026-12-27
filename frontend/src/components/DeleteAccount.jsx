import { useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router'
import { deleteAccount } from '../api.js'
import { setSession } from '../session.js'
import { useConfirming } from '../useConfirming.js'
import AccountForm from './AccountForm.jsx'
import Field from './Field.jsx'

function DeleteAccount() {
  const { user } = useOutletContext()
  const { section, confirming, ask, cancel } = useConfirming()
  const [password, setPassword] = useState('')
  const navigate = useNavigate()

  function finish() {
    setSession(false)
    navigate('/login', {
      replace: true,
      state: { notice: 'Your account and its data are deleted.' },
    })
  }

  return (
    <section className="section card" ref={section}>
      <h2 className="section__title">Delete account</h2>
      <p>
        This deletes your account and all its data, including your saved history. It can’t be
        undone. Encrypted backups keep a copy for up to 14 days. Nothing changes in your repos on
        GitHub.
      </p>
      {confirming ? (
        <AccountForm
          username={user.data?.email}
          submitLabel="Delete my account"
          danger
          onSubmit={() => deleteAccount(password)}
          onSuccess={finish}
          onCancel={() => {
            setPassword('')
            cancel()
          }}
        >
          <Field
            label="Your password"
            type="password"
            autoComplete="current-password"
            maxLength={128}
            value={password}
            onChange={setPassword}
          />
        </AccountForm>
      ) : (
        <button className="button button--danger" type="button" onClick={ask}>
          Delete account
        </button>
      )}
    </section>
  )
}

export default DeleteAccount
