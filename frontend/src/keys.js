const TYPING = 'input, select, textarea, [contenteditable]'
const OVERLAY = "dialog, [role='menu']"

export const MODIFIER = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl'
export const hasModifier = (event) => event.ctrlKey || event.metaKey || event.altKey
export const isInOverlay = (event) => event.target.closest(OVERLAY) !== null
export const isTyping = (event) => event.target.closest(TYPING) !== null
