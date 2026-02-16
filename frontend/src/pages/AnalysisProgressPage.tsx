import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { getStatus, rerun, cancel } from '@services/api'
import type { StatusResponse } from '@app-types/api'
import StatusBadge, { WorkflowTracker } from '@components/StatusBadge'

export default function AnalysisProgressPage() {
  const navigate = useNavigate()
  const [id, setId] = useState<string | null>(null)
  const [status, setStatus] = useState<StatusResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setId(localStorage.getItem('submission_id'))
  }, [])

  useEffect(() => {
    if (!id) return
    let mounted = true
    const tick = async () => {
      try {
        const s = await getStatus(id)
        if (mounted) setStatus(s)
      } catch (e) {
        if (mounted) setError('Status retrieval failed')
      }
    }
    tick()
    const h = setInterval(tick, 4000)
    return () => { mounted = false; clearInterval(h) }
  }, [id])

  const onRerun = async () => { if (id) await rerun(id) }
  const onCancel = async () => { if (id) await cancel(id) }

  return (
    <div className="page">
      <h2>Analysis Progress</h2>
      {!id && <p className="error">No submission found. Please submit a component first.</p>}
      {status && (
        <>
          <div className="current-status">
            <span>Current Stage: </span>
            <StatusBadge stage={status.stage} />
          </div>
          <WorkflowTracker current={status.stage} />
          <div className="actions">
            <button onClick={onRerun}>Rerun Failed Stage</button>
            <button onClick={onCancel}>Cancel</button>
            {status.stage === 'COMPLETED' && (
              <>
                <button onClick={() => navigate('/dashboard')}>View Risk Dashboard</button>
                <button onClick={() => navigate('/report')}>View Report</button>
              </>
            )}
          </div>
        </>
      )}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
