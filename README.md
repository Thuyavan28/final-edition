# Quantum Bank — Quantum AI Fraud Prevention (Winning Edition v3)

> **How do we detect fraud in real time while keeping genuine users unblocked?**

Quantum Bank is a complete hackathon prototype that combines deterministic banking rules, trained classical AI, anomaly detection, cached graph analytics, a same-feature classical/quantum comparison, conditional quantum shadow validation, adaptive authentication, explainable investigation reports, case management, analyst feedback and model-drift monitoring.

## Measured result

The included trained artifacts were produced from **QuantumBank Synthetic Banking Dataset v3**:

- 6,000 total transactions.
- 1,600 records retained from the uploaded MVP.
- 4,400 controlled business-scenario records.
- 601 fraud labels (10.02%).
- Stratified split: 4,200 train / 900 validation / 900 untouched test.

Final shadow-ensemble test result:

| Precision | Recall | F1 | PR-AUC | ROC-AUC | False-positive rate |
|---:|---:|---:|---:|---:|---:|
| 95.9% | 77.8% | 85.9% | 88.0% | 96.8% | 0.37% |

Fraud-category classifier: **94.4% accuracy** and **89.2% macro-F1** across Account Takeover, Card Fraud, Identity Theft, Merchant Fraud, Money Mule and UPI Fraud.

These measurements apply only to the included enriched synthetic prototype dataset. They are not claims of real-bank production performance.

## What changed in the Winning Edition

- Explicit per-model metrics, confusion matrix, FPR, latency and learned fusion weights.
- Two-stage stacking: fast core ensemble plus conditional quantum shadow ensemble.
- Classical RBF-SVM versus quantum fidelity-kernel SVM on the same four features.
- QSVC removed from the default payment path; it runs for disagreement, ambiguity or very-high-value transactions.
- Real graph methods: degree centrality, PageRank, approximate betweenness and community detection.
- Precomputed graph features with optional Redis lookup instead of live multi-hop payment queries.
- Cold-start peer-group baseline for new customers.
- Trained fraud-category classifier.
- SQLite case assignment, notes, TP/FP feedback, closure and audit trail.
- Feedback-based retraining queue and Population Stability Index drift monitoring.
- Live judge demo exposing every stage, score, timing, decision and report.
- Security middleware and RBI/PCI/DPDP/GDPR design-alignment report with a clear non-certification disclaimer.
- Optional Redis, Kafka-compatible Redpanda and PostgreSQL scale profile.
- Complete `reports/` folder with project, model, dataset, quantum, graph, test, demo, judge-Q&A and compliance reports.

## Architecture

```text
Validated transaction
      ↓
Cold-start / customer baseline resolver
      ↓
Rule engine + feature engineering
      ↓
XGBoost + AutoEncoder + cached Graph AI + classical SVM
      ↓
Core stacking meta-learner
      ↓
QSVC shadow validation only for edge cases
      ↓
Full stacking meta-learner
      ↓
Fraud-category classifier
      ↓
Adaptive policy: Approve / OTP / Biometric / Confirmation / Block & Freeze
      ↓
Investigation report + case management + analyst feedback + drift monitoring
```

Policy tiers:

- Risk below 30%: auto-approve when no rule override exists.
- 30%–75%: OTP or medium-risk verification.
- 75%–90%: biometric/high-risk verification.
- 90% and above: hard block unless a specific verified-safe policy path applies; critical rule overrides always contain the transaction.

## Quick start — Windows

```bat
setup.bat
run-all.bat
```

Open:

- Dashboard: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`

## Quick start — Linux/macOS

```bash
bash scripts/setup-linux.sh
bash scripts/run-backend.sh
bash scripts/run-frontend.sh
```

## Retrain and verify

```bash
python -m ml_pipeline.train_models
pytest -q
python scripts/generate_reports.py
```

## Folder structure

```text
quantum-bank-winning-edition/
├── frontend/                    React/Vite analyst and judge demo UI
├── backend/                     FastAPI API, policy, cases, monitoring, security
├── ml_pipeline/                 Data generation, graph features and all training
├── trained_models/              Trained model artifacts, baselines and metrics
├── data/
│   ├── raw/                     Uploaded MVP records
│   ├── processed/               Enhanced and scored datasets
│   ├── test_cases/              Fifteen decision scenarios
│   └── external/                PaySim/Kaggle adapter instructions
├── runtime/                     SQLite case and audit database at runtime
├── tests/                       API, business-rule and case-flow tests
├── reports/                     Final project evidence package
├── docs/                        Supporting technical documentation
├── scripts/                     Setup, training, feedback export and report tools
├── docker-compose.enterprise.yml
├── requirements.txt
└── requirements-enterprise-optional.txt
```

## Key API endpoints

- `POST /api/score`
- `GET /api/dashboard`
- `GET /api/model/metrics`
- `GET /api/model/architecture`
- `GET /api/cases`
- `PATCH /api/cases/{case_id}`
- `POST /api/feedback`
- `GET /api/monitoring/drift`
- `GET /api/monitoring/latency`
- `GET /api/security/compliance`
- `GET /api/graph/cache-status`

## Dataset honesty

The ZIP does not bundle PaySim or the Kaggle Credit Card Fraud CSV. It includes adapters in `ml_pipeline/dataset_adapters.py`. The packaged model is trained on the named QuantumBank synthetic/enriched dataset, and every report preserves that distinction.

## Quantum honesty

The quantum model is a locally simulated four-qubit fidelity-kernel SVM. It is a research benchmark and shadow validator. The project does not claim quantum hardware, quantum speed-up or quantum advantage.

## Latency disclosure

Local benchmark recorded approximately **0.415 ms** per transaction for the classical component batch and **0.684 ms** when the quantum benchmark was included. These are local single-process measurements, not a production concurrency test.

## Start with the reports

Read:

1. `reports/00_EXECUTIVE_SUMMARY.md`
2. `reports/03_MODEL_EVALUATION_REPORT.md`
3. `reports/08_HACKATHON_DEMO_SCRIPT.md`
4. `reports/09_JUDGE_QA.md`
5. `reports/10_REQUIREMENT_TRACEABILITY.md`

final-edition
