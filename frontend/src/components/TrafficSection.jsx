import { useRef, useState } from 'react'
import ChartSection from './ChartSection.jsx'
import DayDetail from './DayDetail.jsx'
import Segmented from './Segmented.jsx'

const KINDS = [
  ['views', 'Views'],
  ['clones', 'Clones'],
]

function TrafficSection({ days, controls, marked, onSelect, ...rest }) {
  const [kind, setKind] = useState('views')
  const content = useRef(null)
  const canShow = onSelect && marked && days?.length > 1

  function close() {
    onSelect(null)
    content.current.querySelector('[role="slider"]').focus({ preventScroll: true })
  }

  return (
    <div className="traffic" ref={content}>
      <ChartSection
        {...rest}
        kind="traffic"
        name={kind === 'views' ? 'Views' : 'Clones'}
        days={days?.map((day) => ({ date: day.date, value: day[kind] }))}
        marked={marked}
        onSelect={onSelect}
        controls={
          <>
            {controls}
            <Segmented legend="Show" options={KINDS} value={kind} onChange={setKind} />
          </>
        }
      >
        {canShow && (
          <DayDetail days={days} time={marked} kind={kind} onSelect={onSelect} onClose={close} />
        )}
      </ChartSection>
      <p className="visually-hidden" role="status">
        {canShow && 'The selected day is shown below the chart.'}
      </p>
    </div>
  )
}

export default TrafficSection
