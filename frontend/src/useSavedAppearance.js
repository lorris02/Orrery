import { useEffect } from 'react'
import { updateAppearance } from './api.js'
import { getUnsaved, markSaved, pickAppearance, setAppearance } from './appearance.js'
import { showToast } from './toast.js'

async function save() {
  const response = await updateAppearance(getUnsaved())
  if (!response.ok) throw new Error('Not saved')
  markSaved()
}

export function useSavedAppearance(user) {
  const { theme, accent } = user ?? {}

  useEffect(() => {
    if (!theme || !accent) return
    const unsaved = getUnsaved()
    setAppearance({ theme, accent, ...unsaved })
    // If this fails, the next visit tries again.
    if (Object.keys(unsaved).length > 0) save().catch(() => {})
  }, [theme, accent])

  return async function change(part) {
    pickAppearance(part)
    try {
      await save()
      showToast('Saved')
    } catch {
      showToast('Not saved to your account. This browser keeps your choice.', () => change(part))
    }
  }
}
