import { Routes, Route, Link, Navigate } from 'react-router-dom'
import SubmissionPage from '@pages/SubmissionPage'
import AnalysisProgressPage from '@pages/AnalysisProgressPage'
import RiskDashboardPage from '@pages/RiskDashboardPage'
import FindingsPage from '@pages/FindingsPage'
import ReportPage from '@pages/ReportPage'

export default function App() {
  return (
    <div className="app">
      <header className="app-header">
        <h1>AI Governance Dashboard</h1>
        <nav>
          <Link to="/submit">Submit</Link>
          <Link to="/progress">Progress</Link>
          <Link to="/dashboard">Risk Dashboard</Link>
          <Link to="/findings">Findings</Link>
          <Link to="/report">Report</Link>
        </nav>
      </header>
      <main className="app-main">
        <Routes>
          <Route path="/" element={<Navigate to="/submit" replace />} />
          <Route path="/submit" element={<SubmissionPage />} />
          <Route path="/progress" element={<AnalysisProgressPage />} />
          <Route path="/dashboard" element={<RiskDashboardPage />} />
          <Route path="/findings" element={<FindingsPage />} />
          <Route path="/report" element={<ReportPage />} />
        </Routes>
      </main>
    </div>
  )
}
