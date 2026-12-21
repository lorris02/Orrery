import { useMemo } from 'react'
import DOMPurify from 'dompurify'

function absolute(value, base) {
  try {
    return new URL(value, base).href
  } catch {
    return ''
  }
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
