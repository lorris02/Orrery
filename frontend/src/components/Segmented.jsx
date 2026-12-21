import { useId } from 'react'

function Segmented({ legend, options, value, onChange }) {
  const name = useId()

  return (
    <fieldset className="segmented">
      <legend className="visually-hidden">{legend}</legend>
      {options.map(([option, label]) => (
        <label className="segmented__option" key={option}>
          <input
            className="segmented__input"
            type="radio"
            name={name}
            checked={value === option}
            onChange={() => onChange(option)}
          />
          {label}
        </label>
      ))}
    </fieldset>
  )
}

export default Segmented
