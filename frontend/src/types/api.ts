// Installation location options
export type InstallationLocation = 'laptop' | 'mobile' | 'sap_data_center' | 'sap_production_server'

// Data processing response type
export type DataProcessingResponse = {
  has_data_processing: boolean
  explanation?: string
}

export type SubmissionCreateRequest = {
  foss_name: string              // FOSS Name (replaces component_name)
  version: string                 // Strict format: X.Y.Z or X.Y
  business_purpose: string        // Max 1000 chars, must be AI-related
  installation_locations: InstallationLocation[]  // At least one required
  data_processing: DataProcessingResponse         // Yes/No with explanation
  repo_url: string
}

export type SubmissionCreateResponse = {
  id: string
  status: 'SUBMITTED' | 'VALIDATED' | 'SCANNED' | 'ANALYZED' | 'AGGREGATED' | 'COMPLETED' | 'FAILED' | 'RECEIVED' | 'VALIDATION_FAILED' | 'ANALYSIS_IN_PROGRESS' | 'ANALYZED' | 'REPORTED'
}

export type StatusResponse = {
  stage: SubmissionCreateResponse['status']
  last_update_time?: string | null
}

export type Finding = {
  title: string
  description: string
  evidence_path?: string | null
  evidence_snippet?: string | null
  cvss?: number | null
  score: number
  level: 'GREEN' | 'YELLOW' | 'RED'
  module_key: string
  category: 'integration_architecture' | 'open_source' | 'ai_governance' | 'privacy_data' | 'security'
}

export type ModuleResult = {
  category: Finding['category']
  level: Finding['level']
  findings_count: number
  findings: Finding[]
  recommendation?: string
  confidence?: number // optional module-level confidence score (0-100)
}

export type ComplianceReport = {
  submission: {
    id: string
    foss_name: string
    version: string
    business_purpose: string
    installation_locations: InstallationLocation[]
    data_processing: DataProcessingResponse
    repo_url: string
    status: SubmissionCreateResponse['status']
  }
  repo_metadata?: {
    commit?: string
    default_branch?: string
  } | null
  analysis_summary?: {
    overall_score?: number
    overall_level?: Finding['level']
    reasons?: string[]
  }
  module_results: ModuleResult[]
  ai_component_assessment?: Record<string, unknown> | null
  recommendations?: Array<{ title: string; remediation: string; priority?: string; link?: string | null }>
  audit_trail?: Array<{ actor: string; action: string; details?: any; timestamp?: string }>
}

export type ReportResponse = { report: ComplianceReport }

export type RerunResponse = { stage_triggered: 'VALIDATION' | 'REPOSITORY_SCAN' | 'DETECTOR_ANALYSIS' | 'RISK_AGGREGATION' | 'REPORT_GENERATION' | 'ADVANCE' }

export type CancelResponse = { status: 'cancelled' }
