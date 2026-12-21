const COLUMNS = 13
const GITHUB_COLUMNS = 2
const LEVELS = ['zero', 'low', 'medium', 'high', 'top']
const STEP_MS = 35

const SQUARES = Array.from({ length: COLUMNS * 7 }, (_, index) => {
  const column = index % COLUMNS
  const row = Math.floor(index / COLUMNS)
  const height = Math.sin(column * 0.7 + row * 1.9) + Math.sin(column * 1.3 - row * 0.8)
  const level = Math.min(4, Math.max(0, Math.round(1.6 + height * 1.1 + column * 0.06)))
  return {
    index,
    column,
    level: LEVELS[level],
    group: column < COLUMNS - GITHUB_COLUMNS ? 'kept' : 'github',
  }
})

function ExampleWall() {
  return (
    <div aria-hidden="true">
      <p className="wall__sides">
        <span className="wall__side wall__side--kept">Only here</span>
        <span className="wall__side wall__side--github">Still on GitHub</span>
      </p>
      <div className="example-wall">
        {SQUARES.map(({ index, column, level, group }) => (
          <span
            className={`example-wall__square wall__day--${group} wall__day--${level}`}
            key={index}
            style={{ animationDelay: `${column * STEP_MS}ms` }}
          />
        ))}
      </div>
    </div>
  )
}

export default ExampleWall
