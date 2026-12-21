import { Check, Monitor, Moon, Sun } from 'lucide-react'
import { THEMES, useAppearance } from '../appearance.js'
import Popover from './Popover.jsx'

const ICONS = { light: Sun, dark: Moon, system: Monitor }

function ThemeMenu({ onChange }) {
  const { theme } = useAppearance()
  const Current = ICONS[theme]
  const [, name] = THEMES.find(([value]) => value === theme)

  return (
    <Popover label={`Theme: ${name}`} icon={<Current size={18} />} side="above">
      {THEMES.map(([value, label]) => {
        const Icon = ICONS[value]
        return (
          <button
            className="popover__item"
            type="button"
            role="menuitemradio"
            tabIndex={-1}
            aria-checked={value === theme}
            key={value}
            onClick={() => onChange({ theme: value })}
          >
            <Icon size={16} /> {label}
            {value === theme && <Check className="popover__tick" size={16} />}
          </button>
        )
      })}
    </Popover>
  )
}

export default ThemeMenu
