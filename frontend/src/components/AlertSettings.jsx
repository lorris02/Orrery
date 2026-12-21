import { useState } from 'react'
import { getAlertSettings, updateAlertSettings } from '../api.js'
import { SERVER_ERROR, useApi } from '../useApi.js'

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

function AlertSettings() {
  const { data, error, reload } = useApi(getAlertSettings)
  const [saving, setSaving] = useState(false)
  const [message, setMessage] = useState('')
  const [saveError, setSaveError] = useState('')

  async function save(changes) {
    setMessage('')
    setSaveError('')
    setSaving(true)
    try {
      const response = await updateAlertSettings(changes)
      if (response.ok) setMessage('Saved.')
      else setSaveError(SERVER_ERROR)
      reload()
    } catch {
      setSaveError(SERVER_ERROR)
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="card card--spaced">
      <h2 className="card__title">Alerts</h2>
      {(error || saveError) && (
        <p className="card__notice" role="alert">
          {error || saveError}
        </p>
      )}
      {!data && !error && <p className="card__notice">Loading…</p>}
      {data && (
        <form className="alert-settings">
          <fieldset className="alert-settings__group" disabled={saving}>
            <legend className="alert-settings__legend">Tell me about</legend>
            {TYPES.map(([name, label]) => (
              <label className="alert-settings__option" key={name}>
                <input
                  type="checkbox"
                  checked={data[name]}
                  onChange={(event) => save({ [name]: event.target.checked })}
                />
                {label}
              </label>
            ))}
          </fieldset>
          <fieldset className="alert-settings__group" disabled={saving}>
            <legend className="alert-settings__legend">In the app</legend>
            {IN_APP_MODES.map(([mode, label]) => (
              <label className="alert-settings__option" key={mode}>
                <input
                  type="radio"
                  name="in_app_mode"
                  checked={data.in_app_mode === mode}
                  onChange={() => save({ in_app_mode: mode })}
                />
                {label}
              </label>
            ))}
          </fieldset>
          <fieldset className="alert-settings__group" disabled={saving}>
            <legend className="alert-settings__legend">Email</legend>
            <label className="alert-settings__option">
              <input
                type="checkbox"
                checked={data.email_enabled}
                onChange={(event) => save({ email_enabled: event.target.checked })}
              />
              Email me these alerts and a weekly summary
            </label>
            {data.email_enabled &&
              EMAIL_MODES.map(([mode, label]) => (
                <label className="alert-settings__option" key={mode}>
                  <input
                    type="radio"
                    name="email_mode"
                    checked={data.email_mode === mode}
                    onChange={() => save({ email_mode: mode })}
                  />
                  {label}
                </label>
              ))}
          </fieldset>
        </form>
      )}
      <p className="card__text" role="status">
        {message}
      </p>
    </section>
  )
}

export default AlertSettings
