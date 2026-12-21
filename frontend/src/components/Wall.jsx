import { useRef, useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import {
  DAY_MS,
  formatChartMonth,
  formatCount,
  formatLongDay,
  formatNumber,
  isOnGithub,
  startOfUtcDay,
} from '../format.js'

const COLUMNS = 13
const ROWS = 7
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
// The weekday names take the first column of the grid.
const FIRST_COLUMN = 2
const LEVELS = ['low', 'medium', 'high', 'top']
const STEPS = {
  ArrowUp: -1,
  ArrowDown: 1,
  ArrowLeft: -ROWS,
  ArrowRight: ROWS,
  Home: -Infinity,
  End: Infinity,
}

const PLACES = { kept: 'Only here', github: 'Still on GitHub' }

function mondayOf(time) {
  const daysSinceMonday = (new Date(time).getUTCDay() + ROWS - 1) % ROWS
  return time - daysSinceMonday * DAY_MS
}

function levelOf(amount, views) {
  if (amount === 0) return 'zero'
  const notMore = views.filter((other) => other <= amount).length
  return LEVELS[Math.ceil((notMore / views.length) * LEVELS.length) - 1]
}

function buildDays(saved, today) {
  const byTime = new Map(saved.map((day) => [Date.parse(day.date), day]))
  const lastSaved = Math.max(...byTime.keys())
  const first = mondayOf(today) - (COLUMNS - 1) * ROWS * DAY_MS
  const days = Array.from({ length: (today - first) / DAY_MS + 1 }, (_, index) => {
    const time = first + index * DAY_MS
    return { time, group: isOnGithub(time) ? 'github' : 'kept', ...byTime.get(time) }
  })
  const views = days.map((day) => day.views).filter((amount) => amount > 0)
  return days.map((day) => {
    if (day.views !== undefined) return { ...day, level: levelOf(day.views, views) }
    // GitHub can still report a newer day, but an older one that is missing is gone.
    const waiting = day.time > lastSaved && day.group === 'github'
    return { ...day, level: waiting ? 'waiting' : 'none' }
  })
}

const isSaved = (day) => day.views !== undefined

function placeText(day) {
  if (isSaved(day)) return PLACES[day.group]
  return day.level === 'waiting' ? 'Not read yet' : 'Not saved'
}

function describe(day) {
  const place = placeText(day)
  const text = place[0].toLowerCase() + place.slice(1)
  const views = isSaved(day) ? `${formatCount(day.views, 'view')}, ` : ''
  return `${formatLongDay(day.time)}: ${views}${text}`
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

function Readout({ day, isFirst, isLast, announced, onStep }) {
  const saved = isSaved(day)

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
          disabled={isFirst}
          onClick={() => onStep(-1)}
        >
          <ChevronLeft size={18} />
        </button>
        <button
          className="button button--secondary button--icon"
          type="button"
          aria-label="Day after"
          disabled={isLast}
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
  const days = buildDays(saved, today)
  const last = days.length - 1
  const [shown, setShown] = useState(() => ({
    index: days.findIndex((day) => day.time === selected),
    announced: false,
  }))
  const grid = useRef(null)
  const newest = days.findLastIndex(isSaved)
  const index = [shown.index, newest, last].find((position) => position >= 0)
  const keep = (position) => Math.min(last, Math.max(0, position))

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
          {WEEKDAYS.map((name, row) => (
            <span className="wall__weekday" key={name} style={{ gridRow: row + 1 }} aria-hidden="true">
              {name}
            </span>
          ))}
          {days.map((day, position) => (
            <button
              className={`wall__day wall__day--${day.group} wall__day--${day.level}`}
              key={day.time}
              type="button"
              style={{
                gridColumn: Math.floor(position / ROWS) + FIRST_COLUMN,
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
            <span className="wall__month" key={column} style={{ gridColumn: column + FIRST_COLUMN }}>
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
          <li className="wall__key">
            <span className="wall__sample wall__day--waiting" /> Not read yet
          </li>
          <li className="wall__key">Stronger color means more views</li>
        </ul>
      </div>
      <Readout
        day={days[index]}
        isFirst={index === 0}
        isLast={index === last}
        announced={shown.announced}
        onStep={(step) => setShown({ index: keep(index + step), announced: true })}
      />
    </div>
  )
}

export default Wall
