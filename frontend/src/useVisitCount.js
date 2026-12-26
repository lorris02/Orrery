import { useEffect } from 'react'

const SITE = 'orrery.jonathanilori.com'
const SCRIPT = 'https://static.cloudflareinsights.com/beacon.min.js'
// Not a secret: every visitor's browser receives it.
const TOKEN = '36e3b8847f4d404f9808bb815f90c931'

const REPORTS = 'https://cloudflareinsights.com/'

let added = false

// The visit itself is sent when the page loads. When the tab is hidden, a second report follows
// with the address open at that time, which can be a private page. Only that one uses sendBeacon.
function blockLaterReports() {
  const sendBeacon = navigator.sendBeacon.bind(navigator)
  navigator.sendBeacon = (url, data) =>
    String(url).startsWith(REPORTS) ? true : sendBeacon(url, data)
}

export function useVisitCount() {
  useEffect(() => {
    if (added || window.location.hostname !== SITE) return
    added = true
    blockLaterReports()
    const script = document.createElement('script')
    script.type = 'module'
    script.src = SCRIPT
    // Without "spa: false" it would also report the private pages someone opens after logging in.
    script.dataset.cfBeacon = JSON.stringify({ token: TOKEN, spa: false })
    document.head.append(script)
  }, [])
}
