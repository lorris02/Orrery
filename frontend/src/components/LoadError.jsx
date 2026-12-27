function LoadError({ what, onRetry }) {
  function retry() {
    // This button goes away while it loads.
    document.getElementById('main')?.focus({ preventScroll: true })
    onRetry()
  }

  return (
    <div className="state" role="alert">
      <p className="state__text">
        {what} couldn’t be loaded. Try again in a moment.
      </p>
      <button className="button button--secondary" type="button" onClick={retry}>
        Try again
      </button>
    </div>
  )
}

export default LoadError
