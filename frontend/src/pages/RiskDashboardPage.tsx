import React, { useEffect, useMemo, useState } from 'react'
import { getReport } from '@services/api'
import type { ReportResponse, ModuleResult } from '@app-types/api'
import RiskBadge from '@components/RiskBadge'
import ModuleCard from '@components/ModuleCard'

const CATEGORY_TITLES: Record<string, string> = {
  integration_architecture: 'Architecture',
  open_source: 'Open Source',
  ai_governance: 'AI Governance',
  privacy_data: 'Privacy',
  security: 'Security',
}

export default function RiskDashboardPage() {
  const [id, setId] = useState<string | null>(null)
  const [report, setReport] = useState<ReportResponse['report'] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => { setId(localStorage.getItem('submission_id')) }, [])
  useEffect(() => {
    if (!id) return
    ;(async () => {
      try { setReport((await getReport(id)).report) } catch (e) { setError('Report not available yet') }
    })()
  }, [id])

  const overallLevel = useMemo(() => report?.analysis_summary?.overall_level || 'YELLOW', [report])
  const sortedModules = useMemo(() => {
    if (!report) return [] as ModuleResult[]
    const order: Record<string, number> = { RED: 0, YELLOW: 1, GREEN: 2 }
    return [...report.module_results].sort((a, b) => order[a.level] - order[b.level])
  }, [report])

  return (
    <div className="page">
      <h2>Risk Dashboard</h2>
      {!report && <p className="hint">Report will be available when the workflow completes.</p>}
      {report && (
        <>
          <div className="overall">
            <h3>Overall Risk</h3>
            <RiskBadge level={overallLevel as any} size="lg" />
          </div>
          <div className="modules-grid">
            {sortedModules.map((m: ModuleResult, idx: number) => (
              <ModuleCard key={idx} title={CATEGORY_TITLES[m.category]} result={m} />
            ))}
          </div>
        </>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
