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

export const TOOLTIP = {
  contentStyle: {
    background: COLORS.raised,
    border: `1px solid ${COLORS.line}`,
    borderRadius: 8,
  },
  itemStyle: { color: COLORS.ink },
  labelStyle: { color: COLORS.grey },
  isAnimationActive: false,
}

const DIGIT_WIDTH = 9
const AXIS_GAP = 10

export const axisWidth = (values) =>
  formatNumber(Math.max(100, ...values)).length * DIGIT_WIDTH + AXIS_GAP
