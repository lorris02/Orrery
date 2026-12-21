import { useState } from 'react'
import { getAlertSettings, updateAlertSettings } from '../api.js'
import { SERVER_ERROR, useApi } from '../useApi.js'
import LoadError from './LoadError.jsx'
import Loading from './Loading.jsx'

const TYPES = [
  ['new_followers', 'New followers'],
  ['lost_followers', 'Lost followers'],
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
  ['instant', 'As it happens, up to 4 emails a day'],
]

function Option({ label, saved, ...inputProps }) {
  return (
    <div className="option">
      <label className="option__label">
        <input className="option__input" {...inputProps} />
        {label}
      </label>
      <span className="option__saved" role="status">
        {saved && 'Saved'}
      </span>
    </div>
  )
}

function AlertSettings() {
  const { data, error, reload } = useApi(getAlertSettings)
  const [changes, setChanges] = useState({})
  const [saved, setSaved] = useState('')
  const [saveError, setSaveError] = useState('')
  const settings = data && { ...data, ...changes }

  async function save(name, value) {
    const previous = settings[name]
    setSaved('')
    setSaveError('')
    setChanges((current) => ({ ...current, [name]: value }))
    try {
      const response = await updateAlertSettings({ [name]: value })
      if (!response.ok) throw new Error('Not saved')
      setSaved(name)
    } catch {
      setChanges((current) => ({ ...current, [name]: previous }))
      setSaveError(SERVER_ERROR)
    }
  }

  const checkbox = (name, label) => (
    <Option
      key={name}
      label={label}
      type="checkbox"
      checked={settings[name]}
      saved={saved === name}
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
      saved={saved === name && settings[name] === mode}
      onChange={() => save(name, mode)}
    />
  )

  return (
    <section className="settings__section" id="alerts" aria-labelledby="alerts-title">
      <h2 className="section__title" id="alerts-title">
        Alerts
      </h2>
      {error && !data && <LoadError what="Your alert settings" onRetry={reload} />}
      {saveError && (
        <p className="error" role="alert">
          {saveError}
        </p>
      )}
      {!data && !error && <Loading what="your alert settings" size="list" />}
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
            {checkbox('email_enabled', 'Email me these alerts and a weekly summary')}
            {settings.email_enabled &&
              EMAIL_MODES.map(([mode, label]) => radio('email_mode', mode, label))}
          </fieldset>
        </form>
      )}
    </section>
  )
}

export default AlertSettings
