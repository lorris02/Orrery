import { useState } from 'react'
import { useLocation } from 'react-router'

// The router counts up for every new entry in the history, but not when the address is replaced.
export const visitNumber = () => window.history.state?.idx ?? 0

export function useVisitNumber() {
  const { key } = useLocation()
  const [visit, setVisit] = useState(() => ({ key, number: visitNumber() }))
  // Read only for a new location, so a page that is fading out keeps its number.
  if (visit.key !== key) setVisit({ key, number: visitNumber() })
  return visit.number
}
