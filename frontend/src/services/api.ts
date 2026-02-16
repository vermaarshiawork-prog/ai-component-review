import axios from 'axios'
import type {
  SubmissionCreateRequest,
  SubmissionCreateResponse,
  StatusResponse,
  ReportResponse,
  RerunResponse,
  CancelResponse,
} from '@app-types/api'

// Normalize API base URL: ensure protocol is present (http://) when using env vars
const rawBase = import.meta.env.VITE_API_BASE_URL
const baseURL = rawBase
  ? (rawBase.startsWith('http://') || rawBase.startsWith('https://') ? rawBase : `http://${rawBase}`)
  : 'http://localhost:8000'
export const api = axios.create({ baseURL })
console.debug('[API] baseURL:', baseURL)

export async function createSubmission(payload: SubmissionCreateRequest) {
  const res = await api.post<SubmissionCreateResponse>('/submissions', payload)
  return res.data
}

export async function getStatus(id: string) {
  const res = await api.get<StatusResponse>(`/submissions/${id}/status`)
  return res.data
}

export async function getReport(id: string) {
  const res = await api.get<ReportResponse>(`/submissions/${id}/report`)
  return res.data
}

export async function rerun(id: string) {
  const res = await api.post<RerunResponse>(`/submissions/${id}/rerun`)
  return res.data
}

export async function cancel(id: string) {
  const res = await api.post<CancelResponse>(`/submissions/${id}/cancel`)
  return res.data
}

// Optional: health check for connectivity debugging
export async function ping() {
  const res = await api.get<{ status: string }>(`/health`)
  return res.data
}
