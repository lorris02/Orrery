import { useEffect, useLayoutEffect, useRef } from 'react'

function Dialog({ label, onClose, children }) {
  const box = useRef(null)

  // Closing before React removes the dialog lets the browser return the focus.
  useLayoutEffect(() => {
    const dialog = box.current
    dialog.showModal()
    return () => dialog.close()
  }, [])

  useEffect(() => {
    const dialog = box.current
    function cancel(event) {
      event.preventDefault()
      onClose()
    }
    function closeOutside(event) {
      if (event.target === dialog) onClose()
    }
    dialog.addEventListener('cancel', cancel)
    dialog.addEventListener('click', closeOutside)
    return () => {
      dialog.removeEventListener('cancel', cancel)
      dialog.removeEventListener('click', closeOutside)
    }
  }, [onClose])

  return (
    <dialog className="dialog" aria-label={label} ref={box}>
      <div className="dialog__content">{children}</div>
    </dialog>
  )
}

export default Dialog
