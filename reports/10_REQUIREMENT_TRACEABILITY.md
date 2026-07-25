# Feedback-to-Implementation Traceability

| Requested improvement | Status | Evidence |
|---|---|---|
| Performance metrics | Implemented | `trained_models/metrics.json; reports/03_MODEL_EVALUATION_REPORT.md; Models UI` |
| Named dataset and imbalance handling | Implemented truthfully | `reports/02_DATASET_AND_TRAINING_REPORT.md; ml_pipeline/dataset_adapters.py` |
| QSVC justification and SVM comparison | Implemented | `reports/04_QUANTUM_BENCHMARK_REPORT.md; Models UI` |
| Cold-start peer baseline | Implemented | `baseline_service.py; peer_profiles.json; Live Demo` |
| Fraud category classification | Implemented/trained | `fraud_type_model.joblib; score response; Cases UI` |
| Case management | Implemented | `SQLite service and Cases UI` |
| Graph latency/cache | Implemented | `precomputed centrality/community context; optional Redis` |
| Focused business narrative | Implemented | `Executive summary and dashboard hero` |
| Compliance/security | Implemented as design alignment | `security middleware; compliance endpoint/report` |
| Live interactive demo | Implemented | `Live Demo page with stage scores, timings and report` |
| Weighted stacking | Implemented/trained | `core_fusion_model.joblib; risk_fusion_model.joblib` |
| Adaptive tiers | Implemented | `0.30 / 0.75 / 0.90 policy with critical overrides` |
| LLM asynchronous path | Implemented as async-ready deterministic default | `investigation_service.py; report timing excluded from decision` |
| Human feedback | Implemented | `analyst_feedback table; /api/feedback; retraining queue` |
| Model drift | Implemented | `PSI baseline and monitoring endpoint/UI` |
| Device fingerprinting | Implemented input contract | `browser, OS, timezone, resolution and device ID fields` |
| Kafka/Redis scalability | Optional scale profile | `docker-compose.enterprise.yml` |
