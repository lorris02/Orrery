import { useRef, useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import {
  DAY_MS,
  GITHUB_DAYS,
  formatChartMonth,
  formatLongDay,
  formatNumber,
  startOfUtcDay,
} from '../format.js'

const COLUMNS = 13
const ROWS = 7
const DAYS = COLUMNS * ROWS
const LEVELS = ['low', 'medium', 'high', 'top']
const STEPS = {
  ArrowUp: -1,
  ArrowDown: 1,
  ArrowLeft: -ROWS,
  ArrowRight: ROWS,
  Home: -DAYS,
  End: DAYS,
}

function findIndex(time, today) {
  const index = DAYS - 1 - (today - time) / DAY_MS
  return Number.isInteger(index) && index >= 0 && index < DAYS ? index : null
}

const keep = (index) => Math.min(DAYS - 1, Math.max(0, index))
const columnOf = (index) => Math.floor(index / ROWS)
const placeOf = (column) => column + (column < COLUMNS - GITHUB_DAYS / ROWS ? 1 : 2)

function levelOf(amount, views) {
  if (amount === undefined) return 'none'
  if (amount === 0) return 'zero'
  const notMore = views.filter((other) => other <= amount).length
  return LEVELS[Math.ceil((notMore / views.length) * LEVELS.length) - 1]
}

function buildDays(saved, today) {
  const byTime = new Map(saved.map((day) => [Date.parse(day.date), day]))
  const days = Array.from({ length: DAYS }, (_, index) => {
    const time = today - (DAYS - 1 - index) * DAY_MS
    return { time, group: index < DAYS - GITHUB_DAYS ? 'kept' : 'github', ...byTime.get(time) }
  })
  const views = days.map((day) => day.views).filter((amount) => amount > 0)
  return days.map((day) => ({ ...day, level: levelOf(day.views, views) }))
}

function placeText({ level, group }) {
  if (level === 'none') return 'Not saved'
  return group === 'kept' ? 'Only here' : 'Still on GitHub'
}

function describe(day) {
  const views = day.level === 'none' ? '' : `${formatNumber(day.views)} views, `
  return `${formatLongDay(day.time)}: ${views}${placeText(day).toLowerCase()}`
}

const monthOf = (day) => new Date(day.time).getUTCMonth()

function findMonths(days) {
  return Array.from({ length: COLUMNS }, (_, column) => column)
    .filter(
      (column) => column > 0 && monthOf(days[column * ROWS]) !== monthOf(days[(column - 1) * ROWS]),
    )
    .map((column) => ({ column, name: formatChartMonth(days[column * ROWS].time) }))
}

function Scale({ group, label }) {
  return (
    <li className="wall__key">
      <span className="wall__scale">
        {LEVELS.map((level) => (
          <span className={`wall__sample wall__day--${group} wall__day--${level}`} key={level} />
        ))}
      </span>
      {label}
    </li>
  )
}

function Readout({ day, index, announced, onStep }) {
  const saved = day.level !== 'none'

  return (
    <div className="wall__readout">
      <div aria-live={announced ? 'polite' : 'off'}>
        <h3 className="wall__date">{formatLongDay(day.time)}</h3>
        <p className={`wall__place wall__place--${saved ? day.group : 'none'}`}>{placeText(day)}</p>
        {saved && (
          <dl className="wall__numbers">
            <div>
              <dt>Views</dt>
              <dd>{formatNumber(day.views)}</dd>
            </div>
            <div>
              <dt>Visitors</dt>
              <dd>{formatNumber(day.unique_views)}</dd>
            </div>
            <div>
              <dt>Clones</dt>
              <dd>{formatNumber(day.clones)}</dd>
            </div>
          </dl>
        )}
      </div>
      <div className="wall__steps">
        <button
          className="button button--secondary button--icon"
          type="button"
          aria-label="Day before"
          disabled={index === 0}
          onClick={() => onStep(-1)}
        >
          <ChevronLeft size={18} />
        </button>
        <button
          className="button button--secondary button--icon"
          type="button"
          aria-label="Day after"
          disabled={index === DAYS - 1}
          onClick={() => onStep(1)}
        >
          <ChevronRight size={18} />
        </button>
      </div>
    </div>
  )
}

function Wall({ saved, selected }) {
  const [today] = useState(() => startOfUtcDay(Date.now()))
  const [shown, setShown] = useState(() => ({
    index: findIndex(selected, today),
    announced: false,
  }))
  const grid = useRef(null)
  const days = buildDays(saved, today)
  const newest = days.findLastIndex((day) => day.level !== 'none')
  const index = shown.index ?? keep(newest)

  function handleKey(event) {
    if (!(event.key in STEPS)) return
    event.preventDefault()
    const next = keep(index + STEPS[event.key])
    setShown({ index: next, announced: false })
    grid.current.querySelectorAll('.wall__day')[next].focus()
  }

  return (
    <div className="wall">
      <div className="wall__board">
        <p className="wall__sides">
          <span className="wall__side wall__side--kept">Only here</span>
          <span className="wall__side wall__side--github">Still on GitHub</span>
        </p>
        <div className="wall__grid" role="group" aria-label="Views per day" ref={grid}>
          {days.map((day, position) => (
            <button
              className={`wall__day wall__day--${day.group} wall__day--${day.level}`}
              key={day.time}
              type="button"
              style={{
                gridColumn: placeOf(columnOf(position)),
                gridRow: (position % ROWS) + 1,
              }}
              tabIndex={position === index ? 0 : -1}
              aria-label={describe(day)}
              aria-pressed={position === index}
              onClick={() => setShown({ index: position, announced: false })}
              onPointerEnter={(event) => {
                if (event.pointerType === 'mouse') setShown({ index: position, announced: false })
              }}
              onKeyDown={handleKey}
            />
          ))}
          {findMonths(days).map(({ column, name }) => (
            <span className="wall__month" key={column} style={{ gridColumn: placeOf(column) }}>
              {name}
            </span>
          ))}
        </div>
        <ul className="wall__legend">
          <Scale group="kept" label="Only here" />
          <Scale group="github" label="Still on GitHub" />
          <li className="wall__key">
            <span className="wall__sample wall__day--none" /> Not saved
          </li>
          <li className="wall__key">Stronger color means more views</li>
        </ul>
      </div>
      <Readout
        day={days[index]}
        index={index}
        announced={shown.announced}
        onStep={(step) => setShown({ index: keep(index + step), announced: true })}
      />
    </div>
  )
}

export default Wall
