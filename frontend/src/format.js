const MINUTE_MS = 60 * 1000
const HOUR_MS = 60 * MINUTE_MS
export const DAY_MS = 24 * HOUR_MS

const clockFormat = new Intl.DateTimeFormat(undefined, { timeStyle: 'short' })
const weekdayFormat = new Intl.DateTimeFormat('en', { weekday: 'long' })
const mediumFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium' })
const agoFormat = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
const chartDayFormat = new Intl.DateTimeFormat(undefined, {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})
const chartDateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeZone: 'UTC' })

export const formatNumber = (value) => value.toLocaleString()
export const formatChartDay = (time) => chartDayFormat.format(time)
export const formatChartDate = (time) => chartDateFormat.format(time)
export const startOfUtcDay = (time) => time - (time % DAY_MS)

function dayName(date) {
  const midnight = (value) => new Date(value).setHours(0, 0, 0, 0)
  const daysAgo = Math.round((midnight(Date.now()) - midnight(date)) / DAY_MS)
  if (daysAgo <= 0) return 'Today'
  if (daysAgo === 1) return 'Yesterday'
  return daysAgo < 7 ? weekdayFormat.format(date) : mediumFormat.format(date)
}

export function formatMoment(value) {
  const date = new Date(value)
  return `${dayName(date)}, ${clockFormat.format(date)}`
}

export function formatAgo(value) {
  const passed = Math.max(0, Date.now() - Date.parse(value))
  if (passed < MINUTE_MS) return 'just now'
  if (passed < HOUR_MS) return agoFormat.format(-Math.floor(passed / MINUTE_MS), 'minute')
  if (passed < DAY_MS) return agoFormat.format(-Math.floor(passed / HOUR_MS), 'hour')
  return agoFormat.format(-Math.floor(passed / DAY_MS), 'day')
}
