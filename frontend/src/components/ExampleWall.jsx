const GITHUB_COLUMNS = 2
const LEVELS = ['zero', 'low', 'medium', 'high', 'top']
const STEP_MS = 35

function buildSquares(columns, onlyGithub) {
  return Array.from({ length: columns * 7 }, (_, index) => {
    const column = index % columns
    const row = Math.floor(index / columns)
    // The newest columns look the same in every size.
    const place = column - columns + 13
    const height = Math.sin(place * 0.7 + row * 1.9) + Math.sin(place * 1.3 - row * 0.8)
    const level = Math.min(4, Math.max(0, Math.round(1.6 + height * 1.1 + place * 0.06)))
    const group = column < columns - GITHUB_COLUMNS ? 'kept' : 'github'
    return {
      index,
      column,
      group,
      level: onlyGithub && group === 'kept' ? 'none' : LEVELS[level],
    }
  })
}

function ExampleWall({ columns = 13, onlyGithub = false }) {
  return (
    <div aria-hidden="true">
      <p className="wall__sides">
        <span className={onlyGithub ? 'wall__place--none' : 'wall__side wall__side--kept'}>
          {onlyGithub ? 'Already deleted' : 'Only here'}
        </span>
        <span className="wall__side wall__side--github">Still on GitHub</span>
      </p>
      <div className="example-wall" style={{ '--columns': columns }}>
        {buildSquares(columns, onlyGithub).map(({ index, column, level, group }) => (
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
