import { useEffect, useId, useRef, useState } from 'react'
import { BookMarked, Keyboard, LogOut, Search, Settings } from 'lucide-react'
import { Link } from 'react-router'
import { formatCount } from '../format.js'
import { PAGES, SETTINGS } from '../places.js'
import { showToast } from '../toast.js'
import { useLogOut } from '../useLogOut.js'
import Dialog from './Dialog.jsx'

const MAX_REPOS = 8
const STEPS = { ArrowDown: 1, ArrowUp: -1 }

const PLACES = [
  ...PAGES.filter((page) => page.path !== '/settings').map((page) => ({ ...page, group: 'Pages' })),
  ...SETTINGS.map(([path, label, words]) => ({
    path: `/settings/${path}`,
    label,
    group: 'Settings',
    words: `settings ${words}`,
    Icon: Settings,
  })),
]

function find(items, query) {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean)
  return items.filter((item) => {
    const text = `${item.label} ${item.words ?? ''}`.toLowerCase()
    return words.every((word) => text.includes(word))
  })
}

function findRepos(repos, query) {
  const start = query.trim().toLowerCase()
  const items = repos.map((repo) => ({
    path: `/repos/${repo.id}`,
    label: repo.name,
    group: 'Repos',
    Icon: BookMarked,
  }))
  const startsWith = (item) => Number(item.label.toLowerCase().startsWith(start))
  return find(items, query)
    .sort((one, other) => startsWith(other) - startsWith(one))
    .slice(0, MAX_REPOS)
}

function Option({ item, id, active, onClose }) {
  const props = {
    className: 'palette__option',
    id,
    role: 'option',
    tabIndex: -1,
    'aria-selected': active,
  }
  const content = (
    <>
      <item.Icon size={18} />
      <span className="palette__name">{item.label}</span>
    </>
  )
  if (item.onSelect) {
    return (
      <button type="button" onClick={item.onSelect} {...props}>
        {content}
      </button>
    )
  }
  return (
    <Link to={item.path} onClick={onClose} {...props}>
      {content}
    </Link>
  )
}

function Palette({ repos, onClose, onShortcuts }) {
  const id = useId()
  const list = useRef(null)
  const logOut = useLogOut()
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const help = { label: 'Keyboard shortcuts', group: 'Help', Icon: Keyboard, onSelect: onShortcuts }
  const leave = {
    label: 'Log out',
    group: 'Account',
    words: 'sign out logout',
    Icon: LogOut,
    onSelect: () => {
      onClose()
      logOut(() => showToast('Not logged out. Please try again.'))
    },
  }
  const items = [
    ...find(PLACES, query),
    ...findRepos(repos, query),
    ...find([leave, help], query),
  ]
  const groups = [...new Set(items.map((item) => item.group))]
  // Named after the place, so a screen reader hears when typing changes the first result.
  const optionId = ({ path, label }) => `${id}-${(path ?? label).replace(/\W+/g, '-')}`

  useEffect(() => {
    list.current.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
  }, [active, query])

  function handleKey(event) {
    if (event.key === 'Enter') {
      event.preventDefault()
      list.current.querySelector('[aria-selected="true"]')?.click()
    } else if (event.key in STEPS && items.length > 0) {
      event.preventDefault()
      setActive((active + STEPS[event.key] + items.length) % items.length)
    }
  }

  return (
    <Dialog label="Search" onClose={onClose}>
      <div className="palette__search">
        <Search className="palette__icon" size={18} />
        <input
          className="palette__input"
          type="text"
          role="combobox"
          aria-label="Search repos, pages, and settings"
          aria-expanded={items.length > 0}
          aria-controls={`${id}-list`}
          aria-activedescendant={items.length > 0 ? optionId(items[active]) : undefined}
          aria-autocomplete="list"
          autoComplete="off"
          spellCheck={false}
          placeholder="Search repos, pages, and settings"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value)
            setActive(0)
          }}
          onKeyDown={handleKey}
        />
        <button className="button button--secondary palette__close" type="button" onClick={onClose}>
          Close
        </button>
      </div>
      <div className="palette__list" id={`${id}-list`} role="listbox" aria-label="Results" ref={list}>
        {groups.map((group) => (
          <div key={group} role="group" aria-labelledby={`${id}-${group}`}>
            <p className="palette__group" id={`${id}-${group}`}>
              {group}
            </p>
            {items.map(
              (item, index) =>
                item.group === group && (
                  <Option
                    key={item.path ?? item.label}
                    item={item}
                    id={optionId(item)}
                    active={index === active}
                    onClose={onClose}
                  />
                ),
            )}
          </div>
        ))}
      </div>
      <p className={items.length > 0 ? 'visually-hidden' : 'palette__empty'} role="status">
        {items.length > 0 ? formatCount(items.length, 'result') : `Nothing matches “${query.trim()}”.`}
      </p>
    </Dialog>
  )
}

export default Palette
