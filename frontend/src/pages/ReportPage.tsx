import React, { useEffect, useState } from 'react'
import { getReport } from '@services/api'
import type { ReportResponse } from '@app-types/api'

export default function ReportPage() {
  const [id, setId] = useState<string | null>(null)
  const [report, setReport] = useState<ReportResponse['report'] | null>(null)

  useEffect(() => { setId(localStorage.getItem('submission_id')) }, [])
  useEffect(() => { if (!id) return; (async () => { setReport((await getReport(id)).report) })() }, [id])

  const onExport = () => {
    if (!report) return
    const blob = new Blob([JSON.stringify({ report }, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `compliance-report-${id}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="page">
      <h2>Report</h2>
      {!report && <p className="hint">Report will be available when the workflow completes.</p>}
      {report && (
        <>
          <div className="actions">
            <button onClick={onExport}>Export JSON</button>
            <button onClick={() => alert('ServiceNow placeholder: request compliance review')}>Request Compliance Review</button>
          </div>
          <pre className="json-view">{JSON.stringify({ report }, null, 2)}</pre>
        </>
      )}
    </div>
  )
}
