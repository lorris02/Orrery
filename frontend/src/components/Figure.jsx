import { formatNumber } from '../format.js'
import { useCountUp } from '../useCountUp.js'

function Count({ value }) {
  return formatNumber(useCountUp(value))
}

function Figure({ label, value, note, kept }) {
  return (
    <div className={kept ? 'figures__item figures__item--kept' : 'figures__item'}>
      <dt className="figures__label">{label}</dt>
      <dd className="figures__value">{typeof value === 'number' ? <Count value={value} /> : (value ?? '–')}</dd>
      {note && <dd className="figures__note">{note}</dd>}
    </div>
  )
}

export default Figure
