import { useEffect, useState } from 'react'
import { flushSync } from 'react-dom'
import { useLocation, useNavigationType } from 'react-router'
import { isStill } from './motion.js'

// The settings tabs are one page, and the focus stays on the tab.
const pageOf = (path) => (path.startsWith('/settings') ? '/settings' : path)

export function startAtTop() {
  // The home page has two addresses, and this one stands for its feature list.
  const features = window.location.pathname === '/features' && document.getElementById('features')
  if (features) features.scrollIntoView()
  else window.scrollTo(0, 0)
  // Without this the focus is lost with the old page, and a screen reader says nothing.
  focusOn(features ? features.querySelector('h2') : document.querySelector('#main h1'))
}

export function focusLinkTo(path) {
  const links = [...document.querySelectorAll('#main a')]
  focusOn(links.find((link) => link.getAttribute('href') === path))
}

function focusOn(element) {
  const place = element ?? document.getElementById('main')
  if (place?.matches('h1, h2')) place.tabIndex = -1
  place?.focus({ preventScroll: true })
}

export function useFadedLocation() {
  const location = useLocation()
  // The browser itself goes back to the old place on Back and Forward.
  const isNew = useNavigationType() !== 'POP'
  const [shown, setShown] = useState(location)
  const samePage = location.pathname === shown.pathname

  useEffect(() => {
    if (samePage) return
    const newPage = isNew && pageOf(location.pathname) !== pageOf(shown.pathname)
    const show = () => {
      flushSync(() => setShown(location))
      if (newPage) startAtTop()
      // After Back, the keyboard continues at the link that was opened.
      else if (!isNew) focusLinkTo(shown.pathname)
    }
    if (!document.startViewTransition || isStill()) {
      queueMicrotask(show)
      return
    }
    // A second click during the fade skips the first one, which rejects its promise.
    document.startViewTransition(show).ready.catch(() => {})
  }, [location, samePage, isNew, shown])

  return samePage ? location : shown
}
