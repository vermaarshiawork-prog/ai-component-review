import React from 'react'

type Props = {
  level: 'GREEN' | 'YELLOW' | 'RED'
  confidence?: number // 0-100
  size?: 'sm' | 'md' | 'lg'
}

const LEVEL_TO_COLOR: Record<string, string> = {
  GREEN: '#2e7d32',
  YELLOW: '#f9a825',
  RED: '#b00020',
}

export default function RiskBadge({ level, confidence, size = 'md' }: Props) {
  const color = LEVEL_TO_COLOR[level]
  const pad = size === 'sm' ? '2px 6px' : size === 'lg' ? '8px 14px' : '4px 10px'
  const fontSize = size === 'sm' ? 11 : size === 'lg' ? 14 : 12
  return (
    <span className="risk-badge" style={{
      backgroundColor: color,
      color: '#fff',
      borderRadius: 999,
      padding: pad,
      fontSize,
      display: 'inline-flex',
      alignItems: 'center',
      gap: 8,
    }}>
      <span>{level}</span>
      {typeof confidence === 'number' && (
        <span style={{
          background: 'rgba(255,255,255,0.2)',
          borderRadius: 999,
          padding: '0 6px',
          fontWeight: 600,
        }}>
          {Math.round(confidence)}%
        </span>
      )}
    </span>
  )
}
