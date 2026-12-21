import { MODIFIER } from '../keys.js'
import Dialog from './Dialog.jsx'

const GROUPS = [
  {
    title: 'Everywhere',
    keys: [
      [[MODIFIER, 'K'], 'Search repos, pages, and settings'],
      [['?'], 'Show these shortcuts'],
      [['Esc'], 'Close what’s open'],
    ],
  },
  {
    title: 'Changes on the overview',
    keys: [
      [['J'], 'Next change'],
      [['K'], 'Previous change'],
      [['E'], 'Mark as read'],
    ],
  },
  {
    title: 'A selected traffic chart',
    keys: [
      [['←', '→'], 'Previous or next day'],
      [['Page Up', 'Page Down'], 'One week back or ahead'],
      [['Home', 'End'], 'First or last day'],
    ],
  },
]

function Shortcuts({ onClose }) {
  return (
    <Dialog label="Keyboard shortcuts" onClose={onClose}>
      <div className="shortcuts">
        <div className="shortcuts__header">
          <h2 className="shortcuts__title">Keyboard shortcuts</h2>
          <button className="button button--secondary" type="button" onClick={onClose}>
            Close
          </button>
        </div>
        {GROUPS.map(({ title, keys }) => (
          <section key={title}>
            <h3 className="shortcuts__group">{title}</h3>
            <dl className="shortcuts__list">
              {keys.map(([names, action]) => (
                <div className="shortcuts__row" key={action}>
                  <dt className="shortcuts__keys">
                    {names.map((name) => (
                      <kbd className="key" key={name}>
                        {name}
                      </kbd>
                    ))}
                  </dt>
                  <dd className="shortcuts__action">{action}</dd>
                </div>
              ))}
            </dl>
          </section>
        ))}
      </div>
    </Dialog>
  )
}

export default Shortcuts
