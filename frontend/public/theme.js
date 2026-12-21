(function () {
  var root = document.documentElement
  var choice = {}
  try {
    choice = JSON.parse(localStorage.getItem('appearance')) || {}
  } catch {
    choice = {}
  }
  var light = matchMedia('(prefers-color-scheme: light)').matches
  var system = light ? 'light' : 'dark'
  root.dataset.theme = choice.theme === 'light' || choice.theme === 'dark' ? choice.theme : system
  root.dataset.accent = choice.accent || 'apricot'
})()
