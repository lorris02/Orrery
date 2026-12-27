import { cutAxis } from '../chartStyle.js'
import { GITHUB_DAYS, formatNumber } from '../format.js'

const STEP = 4
const BAR = 3
const HEIGHT = 32
const CUT_TOP = 4
const CUT_BOTTOM = 7

function Bars({ values }) {
  const top = cutAxis(values)?.top ?? Math.max(...values)
  const kept = values.length - GITHUB_DAYS

  return (
    <svg
      className="recent-views"
      viewBox={`0 0 ${values.length * STEP - 1} ${HEIGHT}`}
      aria-hidden="true"
    >
      {values.map((value, index) => {
        const height = value ? Math.max(2, Math.min(1, value / top) * HEIGHT) : 1
        const x = index * STEP
        const bar = `M${x} ${HEIGHT}V${HEIGHT - height}h${BAR}V${HEIGHT}z`
        const cutBar = `M${x} ${HEIGHT}V${CUT_BOTTOM}h${BAR}V${HEIGHT}zM${x} ${CUT_TOP}V0h${BAR}V${CUT_TOP}z`
        return (
          <path
            className={value ? `recent-views__${index < kept ? 'kept' : 'github'}` : 'recent-views__none'}
            // The place in the list is the day, so it never moves.
            key={index}
            d={value > top ? cutBar : bar}
          />
        )
      })}
    </svg>
  )
}

function RecentViews({ values, total }) {
  if (values.length === 0) return <p className="note">No traffic yet</p>
  if (total === 0) return <p className="note">No views</p>
  return (
    <>
      <Bars values={values} />
      <p className="recent-views__total">
        <strong>{formatNumber(total)}</strong> {total === 1 ? 'view' : 'views'}
        <span className="visually-hidden"> in 30 days</span>
      </p>
    </>
  )
}

export default RecentViews
