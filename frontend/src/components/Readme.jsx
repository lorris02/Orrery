import { useMemo } from 'react'
import DOMPurify from 'dompurify'

function absolute(value, base) {
  try {
    return new URL(value, base).href
  } catch {
    return ''
  }
}

const HEADING_STEP = 2
const LOWEST_HEADING = 6

// The page has its own h1 and a "README" h2 above this text.
function demote(heading) {
  const level = Math.min(LOWEST_HEADING, Number(heading.localName[1]) + HEADING_STEP)
  const lower = heading.ownerDocument.createElement(`h${level}`)
  lower.append(...heading.childNodes)
  heading.replaceWith(lower)
}

function prepare(html, repoUrl) {
  const root = DOMPurify.sanitize(html, {
    RETURN_DOM: true,
    FORBID_TAGS: ['style', 'form', 'input', 'button'],
    FORBID_ATTR: ['style', 'id', 'class', 'srcset'],
  })
  root.querySelectorAll('a[aria-label^="Permalink"]').forEach((link) => link.remove())
  root.querySelectorAll('a[href]').forEach((link) => {
    const href = link.getAttribute('href')
    link.href = absolute(href, href.startsWith('#') ? repoUrl : `${repoUrl}/blob/HEAD/`)
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
  })
  root.querySelectorAll('img[src]').forEach((image) => {
    image.src = absolute(image.getAttribute('src'), `${repoUrl}/raw/HEAD/`)
    image.loading = 'lazy'
  })
  root.querySelectorAll('h1, h2, h3, h4, h5, h6').forEach(demote)
  root.querySelectorAll('pre, table').forEach((block) => {
    block.tabIndex = 0
  })
  return root.innerHTML
}

function Readme({ html, repoUrl }) {
  const safeHtml = useMemo(() => prepare(html, repoUrl), [html, repoUrl])
  return <div className="readme" dangerouslySetInnerHTML={{ __html: safeHtml }} />
}

export default Readme
