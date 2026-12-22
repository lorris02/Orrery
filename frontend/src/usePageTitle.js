import { useEffect } from 'react'

export function usePageTitle(title) {
  useEffect(() => {
    document.title = title
      ? `${title} – Orrery`
      : 'Orrery: keep your GitHub traffic history'
  }, [title])
}
