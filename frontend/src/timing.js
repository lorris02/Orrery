import { formatAround } from './format.js'

const STOPPED = 'Tracking has stopped. Reconnect GitHub in Settings to continue.'

export function changesTiming(connection) {
  if (!connection) return ''
  if (!connection.next_check_at) return STOPPED
  return `New followers and stars show up after the next hourly check, ${formatAround(connection.next_check_at)}.`
}

export function trafficTiming(connection) {
  if (!connection) return ''
  if (connection.first_fetch) return 'Your traffic is on its way.'
  if (!connection.next_traffic_at) return STOPPED
  if (connection.app_installed === false) {
    return 'Traffic shows up here once the GitHub App is installed on your repos.'
  }
  return `Traffic is read once a day. Your next update is ${formatAround(connection.next_traffic_at)}.`
}

export function dailyTiming(connection, what) {
  if (!connection) return ''
  if (!connection.next_day_at) return STOPPED
  return `${what} are saved once a day. This chart starts with the next number, ${formatAround(connection.next_day_at)}.`
}
