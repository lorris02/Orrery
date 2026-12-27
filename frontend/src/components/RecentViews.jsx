import { GITHUB_DAYS, formatNumber } from '../format.js'

const STEP = 4
const BAR = 3
const HEIGHT = 32

function Bars({ values }) {
  const top = Math.max(...values)
  const kept = values.length - GITHUB_DAYS

  return (
    <svg
      className="recent-views"
      viewBox={`0 0 ${values.length * STEP - 1} ${HEIGHT}`}
      aria-hidden="true"
    >
      {values.map((value, index) => {
        const height = value ? Math.max(2, (value / top) * HEIGHT) : 1
        return (
          <rect
            className={value ? `recent-views__${index < kept ? 'kept' : 'github'}` : 'recent-views__none'}
            // The place in the list is the day, so it never moves.
            key={index}
            x={index * STEP}
            y={HEIGHT - height}
            width={BAR}
            height={height}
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
