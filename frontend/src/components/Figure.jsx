import { formatNumber } from '../format.js'

function Figure({ label, value, note }) {
  const text = typeof value === 'number' ? formatNumber(value) : value
  return (
    <div className="figures__item">
      <dt className="figures__label">{label}</dt>
      <dd className="figures__value">{text ?? '–'}</dd>
      {note && <dd className="figures__note">{note}</dd>}
    </div>
  )
}

export default Figure
