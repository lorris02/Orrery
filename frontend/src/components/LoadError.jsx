function LoadError({ what, onRetry }) {
  return (
    <div className="state" role="alert">
      <p className="state__text">
        {what} could not be loaded. Check your connection and try again.
      </p>
      <button className="button button--secondary" type="button" onClick={onRetry}>
        Try again
      </button>
    </div>
  )
}

export default LoadError
