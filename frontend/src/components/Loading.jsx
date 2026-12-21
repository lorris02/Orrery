const PARTS = { text: 1, figures: 4, chart: 24, list: 7, changes: 8, repos: 6 }

function Loading({ what, size = 'text' }) {
  return (
    <div className={`loading loading--${size}`}>
      <span className="visually-hidden">Loading {what}…</span>
      {Array.from({ length: PARTS[size] }, (_, index) => (
        <span className="loading__part" key={index} />
      ))}
    </div>
  )
}

export default Loading
