import { BookMarked, Inbox, Settings, User } from 'lucide-react'

export const PAGES = [
  { path: '/', label: 'Overview', Icon: Inbox },
  { path: '/repos', label: 'Repos', Icon: BookMarked },
  { path: '/profile', label: 'Profile', Icon: User },
  { path: '/settings', label: 'Settings', Icon: Settings },
]

export const SETTINGS = [
  ['account', 'Account', 'email password'],
  ['appearance', 'Appearance', 'theme dark light accent color'],
  ['alerts', 'Notifications', 'alerts email summary'],
  ['github', 'Connected GitHub', 'connect reconnect install'],
  ['danger', 'Danger zone', 'delete account disconnect'],
]
