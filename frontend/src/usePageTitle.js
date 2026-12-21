import { useEffect } from 'react'

export function usePageTitle(title) {
  useEffect(() => {
    document.title = title
      ? `${title} – GitHub Tracker`
      : 'GitHub Tracker: keep your GitHub traffic history'
  }, [title])
}
