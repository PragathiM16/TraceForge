const BASE = import.meta.env.DEV ? '/api/v1' : (import.meta.env.VITE_API_BASE ?? '/api/v1')

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : {}
  if (!res.ok) {
    const detail = data?.detail
    if (typeof detail === 'object') return Promise.reject({ status: res.status, ...detail })
    return Promise.reject({ status: res.status, detail: data?.detail ?? res.statusText })
  }
  return data as T
}

export interface Metrics {
  total_workflows: number
  active_workflows: number
  discovered_evidence: number
  extracted_rules: number
  unresolved_conflicts: number
  approved_specifications: number
  generated_changes: number
  tests_passed: number
  tests_failed: number
  release_ready: boolean
  recent_workflows: { workflow_id: string; name: string; stage: string; status: string; updated_at: string }[]
}

export interface Workflow {
  workflow_id: string
  name: string
  stage: string
  status: string
  blocked_reason: string
  created_at: string
  updated_at: string
  agent_runs: AgentRun[]
}

export interface AgentRun {
  agent: string
  status: string
  started_at: string
  finished_at: string | null
  input_ref: string
  output_ref: string
  error: string
}

export const api = {
  health: () => request<{ status: string; app: string; version: string; llm_adapter: string }>('/health'),
  metrics: () => request<Metrics>('/dashboard/metrics'),
  initDemo: () => request<any>('/demo/init', { method: 'POST' }),
  resetDemo: () => request<any>('/demo/reset', { method: 'POST' }),
  listWorkflows: () => request<{ workflows: Workflow[]; total: number }>('/workflows'),
  getWorkflow: (id: string) => request<Workflow>(`/workflows/${id}`),
  runStage: (id: string, stage: string, body?: any) =>
    request<any>(`/workflows/${id}/${stage}`, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
  approve: (id: string, body: { decision: string; rationale: string; approver: string }) =>
    request<any>(`/workflows/${id}/approvals`, { method: 'POST', body: JSON.stringify(body) }),
  releaseApprove: (id: string, body: { approver: string; rationale: string }) =>
    request<any>(`/workflows/${id}/release-approval`, { method: 'POST', body: JSON.stringify(body) }),
  evidence: (id: string) => request<any>(`/workflows/${id}/evidence`),
  rules: (id: string) => request<any>(`/workflows/${id}/rules`),
  conflicts: (id: string) => request<any>(`/workflows/${id}/conflicts`),
  files: (id: string) => request<any>(`/workflows/${id}/source-files`),
  fileContent: (id: string, path: string) =>
    request<any>(`/workflows/${id}/source-files/content?path=${encodeURIComponent(path)}`),
  upload: (id: string, file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return fetch(`${BASE}/workflows/${id}/upload`, { method: 'POST', body: fd }).then(async (r) => {
      const d = await r.json().catch(() => ({}))
      if (!r.ok) throw { status: r.status, detail: d?.detail ?? 'upload failed' }
      return d
    })
  },
  spec: (id: string) => request<any>(`/workflows/${id}/spec`),
  component: (id: string) => request<any>(`/workflows/${id}/component`),
  changes: (id: string) => request<any>(`/workflows/${id}/changes`),
  testRuns: (id: string) => request<any>(`/workflows/${id}/test-runs`),
  defects: (id: string) => request<any>(`/workflows/${id}/defects`),
  governance: (id: string) => request<any>(`/workflows/${id}/governance-records`),
  traceability: (id: string) => request<any>(`/workflows/${id}/traceability`),
  agents: () => request<any>('/agents'),
  audit: () => request<any>('/audit'),
}
