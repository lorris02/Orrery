import { useEffect } from 'react'
import { showMilestone } from './toast.js'

const STORAGE_KEY = 'star-milestones'
const MILESTONES = [100, 50, 10]

const milestoneOf = (stars) => MILESTONES.find((milestone) => stars >= milestone) ?? 0

export function useMilestones(repos) {
  useEffect(() => {
    if (!repos) return
    try {
      const seen = JSON.parse(localStorage.getItem(STORAGE_KEY)) ?? {}
      const next = { ...seen }
      const reached = repos.filter(({ id, stars }) => {
        const milestone = milestoneOf(stars)
        next[id] = Math.max(milestone, seen[id] ?? 0)
        // A repo this browser hasn't seen before may have had its stars for years.
        return id in seen && milestone > seen[id]
      })
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
      reached.forEach((repo) =>
        showMilestone(`${repo.name} reached ${milestoneOf(repo.stars)} stars.`),
      )
    } catch {
      // Without storage there is no way to show a milestone only once, so none are shown.
    }
  }, [repos])
}
