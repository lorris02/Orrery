import { Component } from 'react'

class ErrorBoundary extends Component {
  state = { broken: false }

  static getDerivedStateFromError() {
    return { broken: true }
  }

  render() {
    if (!this.state.broken) return this.props.children
    return (
      <div className="state state--page" role="alert">
        <h1 className="page__title">This page could not be shown</h1>
        <p className="state__text">Reload it to try again. Your saved history is not affected.</p>
        <button className="button" type="button" onClick={() => window.location.reload()}>
          Reload
        </button>
      </div>
    )
  }
}

export default ErrorBoundary
