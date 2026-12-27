const MINUTE_MS = 60 * 1000
const HOUR_MS = 60 * MINUTE_MS
const ROUND_MS = 5 * MINUTE_MS
export const DAY_MS = 24 * HOUR_MS

// The texts are English, so the dates are too, in the order the reader is used to.
const LOCALE = navigator.language.startsWith('en') ? navigator.language : 'en-GB'

const clockFormat = new Intl.DateTimeFormat(LOCALE, { timeStyle: 'short' })
const weekdayFormat = new Intl.DateTimeFormat(LOCALE, { weekday: 'long' })
const mediumFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium' })
const longDayFormat = new Intl.DateTimeFormat(LOCALE, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
})
const dayTitleFormat = new Intl.DateTimeFormat(LOCALE, {
  weekday: 'long',
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})
const agoFormat = new Intl.RelativeTimeFormat(LOCALE, { numeric: 'auto' })
const chartDayFormat = new Intl.DateTimeFormat(LOCALE, {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
})
const chartMonthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'short', timeZone: 'UTC' })
const chartDateFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'medium', timeZone: 'UTC' })
const monthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'short', year: 'numeric' })
const TIP_DAY = { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' }
const tipDayFormat = new Intl.DateTimeFormat(LOCALE, TIP_DAY)
const tipOldDayFormat = new Intl.DateTimeFormat(LOCALE, { ...TIP_DAY, year: 'numeric' })

export const formatNumber = (value) => value.toLocaleString(LOCALE)
export const formatCount = (amount, word) =>
  `${formatNumber(amount)} ${word}${amount === 1 ? '' : 's'}`
export const formatDate = (value) => mediumFormat.format(new Date(value))
export const formatMonth = (value) => monthFormat.format(new Date(value))
export const formatTime = (value) => clockFormat.format(new Date(value))
export const formatLongDay = (time) => longDayFormat.format(time)
export const formatDayTitle = (time) => dayTitleFormat.format(time)
export const formatChartDay = (time) => chartDayFormat.format(time)
export const formatChartMonth = (time) => chartMonthFormat.format(time)
export const formatChartDate = (time) => chartDateFormat.format(time)
export const formatTipDay = (time) =>
  new Date(time).getUTCFullYear() === new Date().getUTCFullYear()
    ? tipDayFormat.format(time)
    : tipOldDayFormat.format(time)
export const startOfUtcDay = (time) => time - (time % DAY_MS)
export const GITHUB_DAYS = 14
export const isOnGithub = (time) => time > startOfUtcDay(Date.now()) - GITHUB_DAYS * DAY_MS
export const toDateText = (time) => new Date(time).toISOString().slice(0, 10)
export const daysAgo = (days) => toDateText(Date.now() - days * DAY_MS)

export function formatDay(value) {
  const date = new Date(value)
  const midnight = (value) => new Date(value).setHours(0, 0, 0, 0)
  const passed = Math.round((midnight(Date.now()) - midnight(date)) / DAY_MS)
  if (passed <= 0) return 'Today'
  if (passed === 1) return 'Yesterday'
  return passed < 7 ? weekdayFormat.format(date) : mediumFormat.format(date)
}

export function formatUpdated(value) {
  const days = Math.floor((Date.now() - Date.parse(value)) / DAY_MS)
  if (days < 7) return formatAgo(value)
  if (days < 30) return agoFormat.format(-Math.floor(days / 7), 'week')
  return formatDate(value)
}

export function formatAround(value) {
  const time = Math.round(Date.parse(value) / ROUND_MS) * ROUND_MS
  if (time <= Date.now()) return 'within the hour'
  const isToday = new Date(time).toDateString() === new Date().toDateString()
  return `around ${formatTime(time)}${isToday ? '' : ' tomorrow'}`
}

export const formatNextCheck = (value) => (value ? `Next check ${formatAround(value)}.` : '')

export function formatAgo(value) {
  const passed = Math.max(0, Date.now() - Date.parse(value))
  if (passed < MINUTE_MS) return 'just now'
  if (passed < HOUR_MS) return agoFormat.format(-Math.floor(passed / MINUTE_MS), 'minute')
  if (passed < DAY_MS) return agoFormat.format(-Math.floor(passed / HOUR_MS), 'hour')
  return agoFormat.format(-Math.floor(passed / DAY_MS), 'day')
}
