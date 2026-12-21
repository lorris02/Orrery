import { useTooltip } from '../useTooltip.js'

function IconButton({ label, children, ...props }) {
  const tooltip = useTooltip()

  return (
    <span className="tooltip-box" {...tooltip.handlers}>
      <button
        className="button button--secondary button--icon"
        type="button"
        aria-label={label}
        {...props}
      >
        {children}
      </button>
      {tooltip.open && (
        <span className="tooltip" aria-hidden="true">
          {label}
        </span>
      )}
    </span>
  )
}

export default IconButton
