import Field from './Field.jsx'

const LENGTH = 6

function CodeField({ label, value, onChange }) {
  return (
    <Field
      label={label}
      hint="6 digits, valid for 1 hour"
      type="text"
      inputMode="numeric"
      autoComplete="one-time-code"
      pattern="[0-9]{6}"
      value={value}
      onChange={(text) => onChange(text.replace(/\D/g, '').slice(0, LENGTH))}
    />
  )
}

export default CodeField
