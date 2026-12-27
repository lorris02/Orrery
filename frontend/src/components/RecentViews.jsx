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
  // One shape per colour, because a long list of repos has thousands of days.
  const shapes = { none: '', kept: '', github: '' }
  values.forEach((value, index) => {
    const height = value ? Math.max(2, Math.min(1, value / top) * HEIGHT) : 1
    const x = index * STEP
    const bar = `M${x} ${HEIGHT}V${HEIGHT - height}h${BAR}V${HEIGHT}z`
    const cutBar = `M${x} ${HEIGHT}V${CUT_BOTTOM}h${BAR}V${HEIGHT}zM${x} ${CUT_TOP}V0h${BAR}V${CUT_TOP}z`
    const place = index < kept ? 'kept' : 'github'
    shapes[value ? place : 'none'] += value > top ? cutBar : bar
  })

  return (
    <svg
      className="recent-views"
      viewBox={`0 0 ${values.length * STEP - 1} ${HEIGHT}`}
      aria-hidden="true"
    >
      {Object.entries(shapes).map(
        ([name, shape]) => shape && <path className={`recent-views__${name}`} key={name} d={shape} />,
      )}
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
