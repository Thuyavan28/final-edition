# Project Structure — Winning Edition v3

```text
backend/app/
├── api/routes.py                       Complete REST API
├── core/config.py                      Paths and environment settings
├── db/database.py                      SQLite schema, connection and audit log
├── schemas/transaction.py              Transaction, case and feedback validation
├── security/middleware.py              Headers and demo rate limiting
└── services/
    ├── baseline_service.py              Cold-start peer baseline
    ├── business_rule_engine.py          Adaptive security policy
    ├── case_management_service.py       Investigator workflow and feedback
    ├── dashboard_service.py             KPIs and model comparisons
    ├── drift_monitoring_service.py      Population Stability Index
    ├── graph_cache_service.py           Precomputed/Redis graph cache
    ├── investigation_service.py         Evidence report and timeline
    ├── model_registry.py                Shadow-aware inference and fraud type
    └── telemetry_service.py             Runtime latency summaries

ml_pipeline/
├── data_generation.py                  Banking scenario generation
├── dataset_adapters.py                 PaySim and Kaggle mapping
├── features.py                         Behavioural and real graph algorithms
├── train_models.py                     Full reproducible training
├── precompute_graph_features.py        Cache refresh
├── autoencoder.py                      PyTorch anomaly model
├── quantum_kernel.py                   Four-qubit simulator kernel
├── qiskit_qsvc_optional.py             Optional Qiskit benchmark
└── evaluation.py                       Threshold and operational metrics

frontend/src/pages/
├── DashboardPage.jsx                   Metrics, categories and fusion
├── RiskAnalysisPage.jsx                Live judge transaction pipeline
├── CasesPage.jsx                       Assignment, notes and labels
├── MonitoringPage.jsx                  Drift, latency and compliance
├── ModelsPage.jsx                      SVM/QSVC and stacking proof
├── TransactionsPage.jsx                Searchable evidence table
└── GraphPage.jsx                       Relationship sample and algorithms

reports/
├── 00_EXECUTIVE_SUMMARY.md
├── 01_FINAL_PROJECT_REPORT.md
├── 02_DATASET_AND_TRAINING_REPORT.md
├── 03_MODEL_EVALUATION_REPORT.md
├── 04_QUANTUM_BENCHMARK_REPORT.md
├── 05_GRAPH_AI_AND_SCALABILITY_REPORT.md
├── 06_SECURITY_AND_COMPLIANCE_REPORT.md
├── 07_TEST_VALIDATION_REPORT.md
├── 08_HACKATHON_DEMO_SCRIPT.md
├── 09_JUDGE_QA.md
├── 10_REQUIREMENT_TRACEABILITY.md
├── 11_LIMITATIONS_AND_ROADMAP.md
├── 12_DEPLOYMENT_AND_USER_GUIDE.md
├── 13_API_REFERENCE.md
├── Quantum_Bank_Final_Project_Report.html
├── metrics.json
├── model_config.json
├── business_test_cases.json
└── assets/
```
