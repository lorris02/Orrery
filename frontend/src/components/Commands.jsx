import { useCallback, useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { MODIFIER, hasModifier, isInOverlay, isTyping } from '../keys.js'
import IconButton from './IconButton.jsx'
import Palette from './Palette.jsx'
import Shortcuts from './Shortcuts.jsx'

function Commands({ repos }) {
  const [open, setOpen] = useState(null)
  const close = useCallback(() => setOpen(null), [])

  useEffect(() => {
    function handleKey(event) {
      const { key, repeat, ctrlKey, metaKey, altKey, shiftKey } = event
      if ((ctrlKey || metaKey) && !altKey && !shiftKey && key.toLowerCase() === 'k') {
        event.preventDefault()
        if (!repeat) setOpen((current) => (current === 'palette' ? null : 'palette'))
      } else if (key === '?' && !hasModifier(event) && !isTyping(event) && !isInOverlay(event)) {
        event.preventDefault()
        setOpen('shortcuts')
      }
    }
    document.addEventListener('keydown', handleKey)
    return () => document.removeEventListener('keydown', handleKey)
  }, [])

  return (
    <>
      <IconButton
        className="popover__button"
        label="Search"
        hint={`${MODIFIER}+K`}
        side="below"
        aria-haspopup="dialog"
        aria-keyshortcuts={MODIFIER === 'Ctrl' ? 'Control+K' : 'Meta+K'}
        onClick={() => setOpen('palette')}
      >
        <Search size={18} />
      </IconButton>
      {open === 'palette' && (
        <Palette repos={repos} onClose={close} onShortcuts={() => setOpen('shortcuts')} />
      )}
      {open === 'shortcuts' && <Shortcuts onClose={close} />}
    </>
  )
}

export default Commands
