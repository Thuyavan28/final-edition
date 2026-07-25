# API Reference

- `GET /health` — service and model readiness.
- `GET /api/dashboard` — KPIs, model comparison, risk and fraud-category distributions.
- `POST /api/score` — complete live scoring and adaptive-security decision.
- `GET /api/transactions` — searchable scored transactions.
- `GET /api/model/metrics` — full metrics JSON.
- `GET /api/model/architecture` — implemented components, weights and disclosures.
- `GET /api/graph/network` — relationship visualisation sample.
- `GET /api/graph/cache-status` — graph cache backend and entity counts.
- `GET /api/cases` — investigation queue.
- `GET /api/cases/{case_id}` — case detail.
- `PATCH /api/cases/{case_id}` — assignment, notes, status and analyst label.
- `POST /api/feedback` — true-positive/false-positive feedback.
- `GET /api/feedback/summary` — feedback and retraining trigger state.
- `GET /api/monitoring/drift` — PSI feature drift report.
- `GET /api/monitoring/latency` — runtime and training benchmark latency.
- `GET /api/security/compliance` — implemented controls and disclaimer.
- `GET /api/demo/scenarios` — judge demo payloads.
