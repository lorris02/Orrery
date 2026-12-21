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
