const RAW_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
const BASE = RAW_BASE.endsWith('/api') ? RAW_BASE : `${RAW_BASE.replace(/\/$/, '')}/api`

async function request(path, options = {}) {
  const response = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || `Request failed: ${response.status}`)
  }
  return response.json()
}

export const api = {
  dashboard: () => request('/dashboard'),
  architecture: () => request('/model/architecture'),
  metrics: () => request('/model/metrics'),
  graph: () => request('/graph/network'),
  graphCache: () => request('/graph/cache-status'),
  transactions: params => request(`/transactions?${new URLSearchParams(params || {})}`),
  score: payload => request('/score', { method: 'POST', body: JSON.stringify(payload) }),
  cases: () => request('/cases'),
  updateCase: (caseId, payload) => request(`/cases/${caseId}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  feedback: payload => request('/feedback', { method: 'POST', body: JSON.stringify(payload) }),
  drift: () => request('/monitoring/drift'),
  latency: () => request('/monitoring/latency'),
  compliance: () => request('/security/compliance'),
  scenarios: () => request('/demo/scenarios'),
  simulateScenarios: () => request('/simulate/scenarios'),
  simulate: payload => request('/simulate', { method: 'POST', body: JSON.stringify(payload) }),
  explain: payload => request('/explain', { method: 'POST', body: JSON.stringify(payload) }),
  llmInvestigate: payload => request('/llm/investigate', { method: 'POST', body: JSON.stringify(payload) }),
  quantumCircuit: () => request('/quantum/circuit'),
  quantumFeatureSpace: () => request('/quantum/feature-space'),
  quantumState: payload => request('/quantum/state', { method: 'POST', body: JSON.stringify(payload) }),
}
