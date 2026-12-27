import { useState } from 'react'
import { Link } from 'react-router'
import { getAlertSettings, updateAlertSettings } from '../api.js'
import { showToast } from '../toast.js'
import { useApi } from '../useApi.js'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const TYPES = [
  ['new_followers', 'New followers'],
  ['lost_followers', 'Lost followers, a day later in case they come back'],
  ['new_stars', 'New stars'],
  ['lost_stars', 'Lost stars'],
  ['new_forks', 'New forks'],
]

const IN_APP_MODES = [
  ['instant', 'After every hourly check'],
  ['daily', 'One summary a day'],
]

const EMAIL_MODES = [
  ['daily', 'One email a day'],
  ['instant', 'After an hourly check, up to 4 emails a day'],
]

function Option({ label, ...inputProps }) {
  return (
    <div className="option">
      <label className="option__label">
        <input className="option__input" {...inputProps} />
        {label}
      </label>
    </div>
  )
}

function AlertSettings() {
  const { data, error, retry } = useApi(getAlertSettings)
  const [changes, setChanges] = useState({})
  const settings = data && { ...data, ...changes }

  async function save(name, value) {
    const previous = settings[name]
    setChanges((current) => ({ ...current, [name]: value }))
    try {
      const response = await updateAlertSettings({ [name]: value })
      if (!response.ok) throw new Error('Not saved')
      const { email_refused: refused } = await response.json()
      setChanges((current) => ({ ...current, email_refused: refused }))
      showToast('Saved')
    } catch {
      setChanges((current) => ({ ...current, [name]: previous }))
      showToast('Not saved. Please try again.', () => save(name, value))
    }
  }

  const checkbox = (name, label) => (
    <Option
      key={name}
      label={label}
      type="checkbox"
      checked={settings[name]}
      onChange={(event) => save(name, event.target.checked)}
    />
  )
  const radio = (name, mode, label) => (
    <Option
      key={mode}
      label={label}
      type="radio"
      name={name}
      checked={settings[name] === mode}
      onChange={() => save(name, mode)}
    />
  )

  return (
    <section className="section card">
      <h2 className="section__title">Notifications</h2>
      {error && !data && <LoadError what="Your notification settings" onRetry={retry} />}
      {!data && !error && <Loading what="your notification settings" size="list" />}
      {settings && (
        <form>
          <fieldset className="option-group">
            <legend className="option-group__title">Tell me about</legend>
            {TYPES.map(([name, label]) => checkbox(name, label))}
          </fieldset>
          <fieldset className="option-group">
            <legend className="option-group__title">In the app</legend>
            {IN_APP_MODES.map(([mode, label]) => radio('in_app_mode', mode, label))}
          </fieldset>
          <fieldset className="option-group">
            <legend className="option-group__title">Email</legend>
            {checkbox('email_enabled', 'Email me these changes and a weekly summary')}
            {settings.email_enabled && settings.email_refused && (
              <p className="notice">
                Your email address was refused, so these emails are paused.{' '}
                <Link to="/settings/account">Change your address</Link>, or turn this off and on to
                try again.
              </p>
            )}
            {settings.email_enabled &&
              EMAIL_MODES.map(([mode, label]) => radio('email_mode', mode, label))}
          </fieldset>
        </form>
      )}
    </section>
  )
}

export default AlertSettings
