import React from 'react'

type Props = { level: 'GREEN' | 'YELLOW' | 'RED'; size?: 'sm' | 'md' | 'lg' }

export default function RiskIndicator({ level, size = 'md' }: Props) {
  const color = level === 'GREEN' ? '#2e7d32' : level === 'YELLOW' ? '#f9a825' : '#b00020'
  const dim = size === 'sm' ? 10 : size === 'lg' ? 24 : 16
  return (
    <span className="risk-indicator" title={level} style={{ display: 'inline-block' }}>
      <span style={{ width: dim, height: dim, borderRadius: '50%', backgroundColor: color, display: 'inline-block' }} />
      <span style={{ marginLeft: 8, color }}>{level}</span>
    </span>
  )
}
