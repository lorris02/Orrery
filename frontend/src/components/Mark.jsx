const SQUARES = [
  [0, 0, 'low'],
  [1, 0, 'high'],
  [2, 0, 'github'],
  [0, 1, 'high'],
  [1, 1, 'top'],
  [2, 1, 'github'],
  [0, 2, 'top'],
  [1, 2, 'high'],
  [2, 2, 'github'],
]

function Mark() {
  return (
    <svg className="mark" viewBox="0 0 22 22" aria-hidden="true">
      {SQUARES.map(([column, row, level]) => (
        <rect
          className={`mark__day mark__day--${level}`}
          key={`${column} ${row}`}
          x={column * 8}
          y={row * 8}
          width="6"
          height="6"
          rx="1.5"
        />
      ))}
    </svg>
  )
}

export default Mark
