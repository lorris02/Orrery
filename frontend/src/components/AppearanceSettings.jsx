import { useOutletContext } from 'react-router'
import { ACCENTS, THEMES, useAppearance } from '../appearance.js'

function Choice({ kind, value, label, checked, onChange }) {
  return (
    <label className="choice">
      <input
        className="choice__input"
        type="radio"
        name={kind}
        checked={checked}
        onChange={() => onChange({ [kind]: value })}
      />
      <span className={`choice__sample choice__sample--${value}`} />
      {label}
    </label>
  )
}

function AppearanceSettings() {
  const chosen = useAppearance()
  const { changeAppearance } = useOutletContext()
  const group = (kind, title, options) => (
    <fieldset className="option-group">
      <legend className="option-group__title">{title}</legend>
      <div className="choices">
        {options.map(([value, label]) => (
          <Choice
            key={value}
            kind={kind}
            value={value}
            label={label}
            checked={chosen[kind] === value}
            onChange={changeAppearance}
          />
        ))}
      </div>
    </fieldset>
  )

  return (
    <section className="section card">
      <h2 className="section__title">Appearance</h2>
      <p className="note">Saved to your account, so it’s the same on every device.</p>
      {group('theme', 'Theme', THEMES)}
      {group('accent', 'Accent color', ACCENTS)}
      <p className="note">
        The accent marks buttons, links, and days saved only here. Green always means still on
        GitHub.
      </p>
    </section>
  )
}

export default AppearanceSettings
