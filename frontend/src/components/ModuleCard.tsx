import React, { useMemo, useState } from 'react'
import RiskBadge from './RiskBadge'
import type { ModuleResult, Finding } from '@app-types/api'

type Props = { result: ModuleResult; title: string }

export default function ModuleCard({ result, title }: Props) {
  const [expanded, setExpanded] = useState(false)
  const [showRecs, setShowRecs] = useState(false)

  const groups = useMemo(() => {
    const base: Record<'RED'|'YELLOW'|'GREEN', Finding[]> = { RED: [], YELLOW: [], GREEN: [] }
    for (const f of result.findings) base[f.level].push(f)
    // Sort each group by CVSS desc then score desc for more meaningful ordering
    const sortFn = (a: Finding, b: Finding) => {
      const ac = a.cvss ?? -1, bc = b.cvss ?? -1
      if (ac !== bc) return bc - ac
      return b.score - a.score
    }
    base.RED.sort(sortFn); base.YELLOW.sort(sortFn); base.GREEN.sort(sortFn)
    return base
  }, [result.findings])

  const derivedConfidence = useMemo(() => {
    if (typeof result.confidence === 'number') return result.confidence
    // Derive a simple confidence heuristic from evidence presence
    const withPath = result.findings.filter(f => !!f.evidence_path).length
    const withSnippet = result.findings.filter(f => !!f.evidence_snippet).length
    const highCvss = result.findings.some(f => (f.cvss ?? 0) >= 7)
    let c = 50 + withPath * 8 + withSnippet * 6 + (highCvss ? 6 : 0)
    if (result.findings.length === 0) c = 40
    return Math.max(30, Math.min(98, c))
  }, [result])

  return (
    <div className="module-card">
      <div className="module-header" onClick={() => setExpanded(!expanded)}>
        <div className="module-title">
          <h3>{title}</h3>
          <div className="module-meta">
            <RiskBadge level={result.level} confidence={derivedConfidence} />
            <span className="module-count">{result.findings_count} findings</span>
          </div>
        </div>
        <button className="expand-btn" aria-expanded={expanded}>
          {expanded ? 'Collapse' : 'Expand'}
        </button>
      </div>
      {expanded && (
        <div className="module-body">
          <div className="severity-groups">
            {(['RED','YELLOW','GREEN'] as const).map((lvl) => (
              <div key={lvl} className={`severity-group ${lvl.toLowerCase()}`}>
                <div className="group-header">
                  <span className={`group-badge ${lvl.toLowerCase()}`}>{lvl}</span>
                  <span className="group-count">{groups[lvl].length}</span>
                </div>
                <ul className="findings-list">
                  {groups[lvl].map((f, idx) => (
                    <li key={`${lvl}-${idx}`} className="finding-item">
                      <div className="finding-head">
                        <div className="finding-title">{f.title}</div>
                        {f.cvss != null && <div className="finding-cvss">CVSS {f.cvss}</div>}
                      </div>
                      <div className="finding-desc">{f.description}</div>
                      {f.evidence_path && (
                        <div className="finding-evidence">Source: <code>{f.evidence_path}</code></div>
                      )}
                      {f.evidence_snippet && (
                        <pre className="finding-snippet">{f.evidence_snippet}</pre>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="module-recommendations">
            <button className="expand-btn" onClick={() => setShowRecs(!showRecs)} aria-expanded={showRecs}>
              {showRecs ? 'Hide Recommendations' : 'Show Recommendations'}
            </button>
            {showRecs && (
              <div className="recommendation-body">
                <p>{result.recommendation || 'No specific recommendations provided.'}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
