import React, { useEffect, useState } from 'react'
import { getReport } from '@services/api'
import type { ReportResponse, ModuleResult } from '@app-types/api'

export default function FindingsPage() {
  const [id, setId] = useState<string | null>(null)
  const [report, setReport] = useState<ReportResponse['report'] | null>(null)

  useEffect(() => { setId(localStorage.getItem('submission_id')) }, [])
  useEffect(() => {
    if (!id) return
    ;(async () => { setReport((await getReport(id)).report) })()
  }, [id])

  return (
    <div className="page">
      <h2>Detailed Findings</h2>
      {!report && <p className="hint">Report will be available when the workflow completes.</p>}
      {report && (
        <div className="findings-by-module">
          {report.module_results.map((m: ModuleResult, idx: number) => (
            <div key={idx} className="module-details">
              <h3>{m.category}</h3>
              <ul className="findings-list">
                {m.findings.map((f, j) => (
                  <li key={j}>
                    <div className="finding-title">{f.title}</div>
                    <div className="finding-desc">{f.description}</div>
                    {f.evidence_path && <div className="finding-evidence">Evidence: {f.evidence_path}</div>}
                    {f.evidence_snippet && <pre className="finding-snippet">{f.evidence_snippet}</pre>}
                    {f.cvss != null && <div className="finding-cvss">CVSS: {f.cvss}</div>}
                  </li>
                ))}
              </ul>
              {m.recommendation && (
                <div className="recommendation">
                  <strong>Recommendation:</strong> {m.recommendation}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
