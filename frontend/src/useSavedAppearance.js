import { useEffect } from 'react'
import { updateAppearance } from './api.js'
import { setAppearance } from './appearance.js'
import { showToast } from './toast.js'

export function useSavedAppearance(user) {
  const { theme, accent } = user ?? {}

  useEffect(() => {
    if (theme && accent) setAppearance({ theme, accent })
  }, [theme, accent])

  return async function change(part) {
    setAppearance(part)
    try {
      const response = await updateAppearance(part)
      if (!response.ok) throw new Error('Not saved')
      showToast('Saved')
    } catch {
      showToast('Not saved to your account. This browser keeps your choice.', () => change(part))
    }
  }
}
