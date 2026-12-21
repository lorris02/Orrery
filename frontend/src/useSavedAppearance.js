import { useEffect, useState } from 'react'
import { updateAppearance } from './api.js'
import { setAppearance } from './appearance.js'

export function useSavedAppearance(user) {
  const [error, setError] = useState('')
  const { theme, accent } = user ?? {}

  useEffect(() => {
    if (theme && accent) setAppearance({ theme, accent })
  }, [theme, accent])

  async function change(part) {
    setAppearance(part)
    setError('')
    try {
      const response = await updateAppearance(part)
      if (!response.ok) throw new Error('Not saved')
    } catch {
      setError(
        'Not saved to your account. This browser keeps your choice. Select it again to retry.',
      )
    }
  }

  return { change, error }
}
