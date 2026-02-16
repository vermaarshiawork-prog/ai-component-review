import React from 'react'
import type { StatusResponse } from '@app-types/api'

type Props = { stage: StatusResponse['stage'] }

const STAGE_ORDER: StatusResponse['stage'][] = [
  'SUBMITTED', 'VALIDATED', 'SCANNED', 'ANALYZED', 'AGGREGATED', 'COMPLETED', 'FAILED'
]

export default function StatusBadge({ stage }: Props) {
  const color = stage === 'FAILED' ? '#b00020' : stage === 'COMPLETED' ? '#2e7d32' : '#f9a825'
  return (
    <span className="status-badge" style={{ backgroundColor: color }}>
      {stage}
    </span>
  )
}

export function WorkflowTracker({ current }: { current: StatusResponse['stage'] }) {
  return (
    <div className="workflow-tracker">
      {STAGE_ORDER.map((s, idx) => {
        const activeIndex = STAGE_ORDER.indexOf(current)
        const done = activeIndex > idx
        const active = activeIndex === idx
        return (
          <div key={s} className={`stage ${done ? 'done' : ''} ${active ? 'active' : ''}`}>
            <div className="dot" />
            <div className="label">{s}</div>
          </div>
        )
      })}
    </div>
  )
}
