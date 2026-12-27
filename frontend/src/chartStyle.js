import { formatNumber } from './format.js'

export const COLORS = {
  accent: 'var(--mark)',
  accentText: 'var(--accent)',
  green: 'var(--green)',
  ink: 'var(--ink)',
  grey: 'var(--dim)',
  line: 'var(--line)',
  raised: 'var(--raise)',
}

export const TICK = { fill: COLORS.grey, fontSize: 13 }

const DIGIT_WIDTH = 9
const AXIS_GAP = 10

export const axisWidth = (values) =>
  formatNumber(Math.max(100, ...values)).length * DIGIT_WIDTH + AXIS_GAP

const NICE = [1, 2, 5, 10]
const TICKS = 4
const FAR_ABOVE = 3
const ROOM = 1.3
// Below this, every day is quiet and a cut would only confuse.
const BUSY = 20

function niceStep(size) {
  const power = 10 ** Math.floor(Math.log10(size))
  return Math.max(1, Math.ceil(NICE.find((step) => step * power >= size) * power))
}

const ticksBetween = (low, high, step) =>
  Array.from({ length: Math.round((high - low) / step) + 1 }, (_, index) => low + index * step)

// Null when no day is far above the rest, so nothing has to be cut.
export function cutAxis(values) {
  const sorted = values.filter((value) => value !== null).sort((one, other) => other - one)
  const busyDays = Math.max(1, Math.floor(sorted.length * 0.05))
  const usual = sorted[busyDays] ?? 0
  if (usual === 0 || sorted[0] <= Math.max(BUSY, usual * FAR_ABOVE)) return null
  const step = niceStep((usual * ROOM) / TICKS)
  const top = Math.ceil((usual * ROOM) / step) * step
  return { top, ticks: ticksBetween(0, top, step) }
}

// A line shows change, so its axis can start above 0. The smallest range keeps one star from looking like a jump.
export function closeAxis(values) {
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = Math.max(max - min, max * 0.05, TICKS)
  const step = niceStep(range / 3)
  const low = Math.max(0, Math.floor((min - range * 0.1) / step) * step)
  const high = Math.ceil((max + range * 0.05) / step) * step
  return { low, ticks: ticksBetween(low, high, step) }
}
