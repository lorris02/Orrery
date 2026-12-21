import { useEffect, useMemo, useRef } from 'react'
import DOMPurify from 'dompurify'
import { showToast } from '../toast.js'

const COPIED_MS = 1500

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

function addCopyButton(block) {
  const page = block.ownerDocument
  const frame = page.createElement('div')
  const button = page.createElement('button')
  frame.className = 'readme__code'
  button.className = 'readme__copy'
  button.type = 'button'
  button.ariaLive = 'polite'
  button.textContent = 'Copy'
  block.replaceWith(frame)
  frame.append(block, button)
}

async function copyCode(event) {
  const button = event.target.closest('.readme__copy')
  if (!button) return
  try {
    await navigator.clipboard.writeText(button.previousSibling.textContent.trimEnd())
    button.textContent = 'Copied'
    setTimeout(() => {
      button.textContent = 'Copy'
    }, COPIED_MS)
  } catch {
    showToast('Not copied. Your browser blocked it.')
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
  root.querySelectorAll('h1, h2, h3, h4, h5, h6').forEach(demote)
  root.querySelectorAll('pre, table').forEach((block) => {
    block.tabIndex = 0
  })
  root.querySelectorAll('pre').forEach(addCopyButton)
  return root.innerHTML
}

function Readme({ html, repoUrl }) {
  const safeHtml = useMemo(() => prepare(html, repoUrl), [html, repoUrl])
  const box = useRef(null)

  useEffect(() => {
    const readme = box.current
    readme.addEventListener('click', copyCode)
    return () => readme.removeEventListener('click', copyCode)
  }, [])

  return <div className="readme" ref={box} dangerouslySetInnerHTML={{ __html: safeHtml }} />
}

export default Readme
