const reduced = window.matchMedia('(prefers-reduced-motion: reduce)')

export const isStill = () => reduced.matches
