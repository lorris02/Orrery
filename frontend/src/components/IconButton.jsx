import { useTooltip } from '../useTooltip.js'

function IconButton({ label, hint, side, disabled, onClick, children, ...props }) {
  const tooltip = useTooltip()

  return (
    <span className="tooltip-box" {...tooltip.handlers}>
      <button
        className="button button--secondary button--icon"
        type="button"
        aria-label={label}
        aria-disabled={disabled}
        onClick={disabled ? undefined : onClick}
        {...props}
      >
        {children}
      </button>
      {tooltip.open && (
        <span className={side ? `tooltip tooltip--${side}` : 'tooltip'} aria-hidden="true">
          {label} {hint}
        </span>
      )}
    </span>
  )
}

export default IconButton
