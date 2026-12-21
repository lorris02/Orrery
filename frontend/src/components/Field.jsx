import { useId, useState } from 'react'
import { Eye, EyeOff } from 'lucide-react'
import IconButton from './IconButton.jsx'

function Field({ label, hint, onChange, type, ...inputProps }) {
  const id = useId()
  const hintId = `${id}-hint`
  const [shown, setShown] = useState(false)
  const isPassword = type === 'password'

  const input = (
    <input
      className="field__input"
      id={id}
      type={shown ? 'text' : type}
      required
      aria-describedby={hint ? hintId : undefined}
      onChange={(event) => onChange(event.target.value)}
      {...inputProps}
    />
  )

  return (
    <div className="field">
      <label className="field__label" htmlFor={id}>
        {label}
      </label>
      {isPassword ? (
        <div className="field__password">
          {input}
          <IconButton
            className="field__toggle"
            side="above"
            label={shown ? 'Hide password' : 'Show password'}
            onClick={() => setShown(!shown)}
          >
            {shown ? <EyeOff size={18} /> : <Eye size={18} />}
          </IconButton>
        </div>
      ) : (
        input
      )}
      {hint && (
        <p className="field__hint" id={hintId}>
          {hint}
        </p>
      )}
    </div>
  )
}

export default Field
