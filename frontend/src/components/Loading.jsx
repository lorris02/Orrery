function Loading({ what, size = 'text' }) {
  return (
    <div className={`loading loading--${size}`}>
      <span className="visually-hidden">Loading {what}…</span>
    </div>
  )
}

export default Loading
