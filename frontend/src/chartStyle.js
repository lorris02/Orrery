import { formatNumber } from './format.js'

export const COLORS = {
  apricot: '#ffb27a',
  green: '#5cc48a',
  ink: '#f0f1f3',
  soft: '#c3c9d2',
  grey: '#a9b0bb',
  line: '#3a3f49',
  raised: '#31353e',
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
