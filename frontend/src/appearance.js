import { useSyncExternalStore } from 'react'

export const THEMES = [
  ['light', 'Light'],
  ['dark', 'Dark'],
  ['system', 'System'],
]

export const ACCENTS = [
  ['apricot', 'Apricot'],
  ['blue', 'Blue'],
  ['violet', 'Violet'],
  ['graphite', 'Graphite'],
]

const STORAGE_KEY = 'appearance'
const UNSAVED_KEY = 'appearance-unsaved'
const DEFAULTS = { theme: 'system', accent: 'apricot' }
const systemLight = window.matchMedia('(prefers-color-scheme: light)')
const listeners = new Set()
let choice = read()
// What was picked here but isn't in the account yet, for example before logging in.
let unsaved = readUnsaved()

function isKnown(options, value) {
  return options.some(([option]) => option === value)
}

function read() {
  try {
    const { theme, accent } = { ...DEFAULTS, ...JSON.parse(localStorage.getItem(STORAGE_KEY)) }
    return {
      theme: isKnown(THEMES, theme) ? theme : DEFAULTS.theme,
      accent: isKnown(ACCENTS, accent) ? accent : DEFAULTS.accent,
    }
  } catch {
    return DEFAULTS
  }
}

function readUnsaved() {
  try {
    return JSON.parse(localStorage.getItem(UNSAVED_KEY)) ?? {}
  } catch {
    return {}
  }
}

function store(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Without storage the choice lasts until the page is closed.
  }
}

function keepUnsaved(part) {
  unsaved = part
  store(UNSAVED_KEY, unsaved)
}

function show() {
  const system = systemLight.matches ? 'light' : 'dark'
  const { dataset } = document.documentElement
  dataset.theme = choice.theme === 'system' ? system : choice.theme
  dataset.accent = choice.accent
  listeners.forEach((listener) => listener())
}

export function setAppearance({ theme = choice.theme, accent = choice.accent }) {
  if (theme === choice.theme && accent === choice.accent) return
  choice = { theme, accent }
  store(STORAGE_KEY, choice)
  show()
}

export function pickAppearance(part) {
  keepUnsaved({ ...unsaved, ...part })
  setAppearance(part)
}

export const getUnsaved = () => unsaved
export const markSaved = () => keepUnsaved({})

function subscribe(listener) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export const useAppearance = () => useSyncExternalStore(subscribe, () => choice)

systemLight.addEventListener('change', show)
window.addEventListener('storage', (event) => {
  if (event.key !== STORAGE_KEY) return
  choice = read()
  show()
})
show()
