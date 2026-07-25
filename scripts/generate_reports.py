from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
ASSETS = REPORTS / "assets"
METRICS = json.loads((ROOT / "trained_models" / "metrics.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "trained_models" / "model_config.json").read_text(encoding="utf-8"))
CASES = json.loads((ROOT / "data" / "test_cases" / "business_test_cases.json").read_text(encoding="utf-8"))
REPORTS.mkdir(parents=True, exist_ok=True)
ASSETS.mkdir(parents=True, exist_ok=True)

MODELS = ["xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "core_fusion", "shadow_fusion"]
LABELS = {
    "xgboost": "XGBoost", "autoencoder": "AutoEncoder", "graph": "Graph AI",
    "classical_svm": "Classical SVM", "quantum": "Quantum kernel", "rules": "Rules",
    "core_fusion": "Core stacking", "shadow_fusion": "Shadow ensemble",
}


def pct(value: float, digits: int = 1) -> str:
    return f"{100 * float(value):.{digits}f}%"


def metric_table() -> str:
    rows = ["| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |", "|---|---:|---:|---:|---:|---:|---:|"]
    for key in MODELS:
        item = METRICS[key]
        rows.append(f"| {LABELS[key]} | {pct(item['precision'])} | {pct(item['recall'])} | {pct(item['f1'])} | {pct(item['pr_auc'])} | {pct(item['roc_auc'])} | {pct(item['false_positive_rate'], 2)} |")
    return "\n".join(rows)


def write(name: str, content: str) -> None:
    (REPORTS / name).write_text(content.strip() + "\n", encoding="utf-8")


# Standalone figures
names = [LABELS[key] for key in MODELS]
f1_values = [METRICS[key]["f1"] * 100 for key in MODELS]
plt.figure(figsize=(11, 5.5))
plt.bar(names, f1_values)
plt.ylabel("F1 score (%)")
plt.title("Model and ensemble F1 comparison")
plt.xticks(rotation=25, ha="right")
plt.tight_layout()
plt.savefig(ASSETS / "model_f1_comparison.png", dpi=170)
plt.close()

final_cm = METRICS["shadow_fusion"]["confusion_matrix"]
plt.figure(figsize=(5.5, 4.8))
plt.imshow([[final_cm["tn"], final_cm["fp"]], [final_cm["fn"], final_cm["tp"]]])
plt.xticks([0, 1], ["Predicted normal", "Predicted fraud"])
plt.yticks([0, 1], ["Actual normal", "Actual fraud"])
for i, row in enumerate([[final_cm["tn"], final_cm["fp"]], [final_cm["fn"], final_cm["tp"]]]):
    for j, value in enumerate(row):
        plt.text(j, i, str(value), ha="center", va="center")
plt.title("Shadow ensemble confusion matrix")
plt.tight_layout()
plt.savefig(ASSETS / "confusion_matrix.png", dpi=170)
plt.close()

weights = METRICS["fusion_design"]["full_weights"]
plt.figure(figsize=(9, 4.8))
plt.bar([key.replace("_", " ") for key in weights], [value * 100 for value in weights.values()])
plt.ylabel("Normalised coefficient weight (%)")
plt.title("Full stacking meta-learner weights")
plt.xticks(rotation=20, ha="right")
plt.tight_layout()
plt.savefig(ASSETS / "fusion_weights.png", dpi=170)
plt.close()

final = METRICS["shadow_fusion"]
dataset = METRICS["dataset"]
quantum = METRICS["quantum"]
classical = METRICS["classical_svm"]
fraud_type = METRICS["fraud_type_classifier"]
latency = METRICS["latency"]

write("00_EXECUTIVE_SUMMARY.md", f"""
# Quantum Bank — Executive Summary

## Winning business question

**How do we detect fraud in real time while keeping genuine users unblocked?**

Quantum Bank answers this with a rule-first, multi-model fraud pipeline. XGBoost is the primary classifier, an AutoEncoder identifies novel behaviour, graph analytics identifies linked entities, a classical SVM provides the same-feature baseline for the quantum experiment, and a locally simulated quantum kernel runs only as a shadow validator for ambiguous or very-high-value cases. A two-stage stacking meta-learner produces the final model score. Authentication evidence is applied afterward by a deterministic policy engine.

## Measured prototype result

- Dataset: **{dataset['name']}**.
- Records: **{dataset['rows']:,}**, including **{dataset['uploaded_rows_retained']:,} uploaded MVP records** and **{dataset['augmented_rows']:,} controlled scenario records**.
- Fraud rate: **{pct(dataset['fraud_rate'], 2)}**.
- Final precision: **{pct(final['precision'])}**.
- Final recall: **{pct(final['recall'])}**.
- Final F1: **{pct(final['f1'])}**.
- Final ROC-AUC: **{pct(final['roc_auc'])}**.
- False-positive rate: **{pct(final['false_positive_rate'], 2)}**.
- Fraud-category classifier: **{pct(fraud_type['accuracy'])} accuracy**, **{pct(fraud_type['macro_f1'])} macro-F1**.
- All **{len(CASES)} supplied business scenarios** are regression tested.

These measurements apply only to the included enriched synthetic prototype dataset. They are not claims of bank-production performance.

## Main winning differentiators

1. Live judge-controlled transaction simulation exposing every processing stage.
2. Explicit model comparison, confusion matrix, latency disclosure and fusion weights.
3. Quantum positioned honestly as conditional research validation, not production magic.
4. Precomputed graph centrality/community features with optional Redis cache.
5. Cold-start peer-group baseline for new customers.
6. Fraud-category classification and full investigation case workflow.
7. Human feedback, retraining queue and feature-drift monitoring.
8. Security and compliance design alignment with clear non-certification disclosure.
""")

write("01_FINAL_PROJECT_REPORT.md", f"""
# Quantum Bank — Final Project Report

## 1. Problem statement

Banks must detect evolving fraud without creating excessive friction for genuine customers. Single-model systems often miss unseen anomalies, fail to identify linked fraud rings, provide weak explanations, and separate authentication from fraud decisions. Quantum Bank implements a measurable prototype that combines specialist models with deterministic banking policy.

## 2. Implemented solution

```text
Encrypted/API-validated transaction
        ↓
Cold-start baseline resolver
        ↓
Rule engine + feature engineering
        ↓
XGBoost + AutoEncoder + cached Graph AI + classical SVM
        ↓
Core stacking score
        ↓
Conditional quantum shadow validation
        ↓
Full stacking score when invoked
        ↓
Fraud-category classifier
        ↓
Adaptive security policy
        ↓
Approve / OTP / biometric / confirmation / block & freeze
        ↓
Asynchronous-ready report + case management + feedback
```

## 3. Main modules

- React/Vite security-operations dashboard.
- FastAPI backend with validated contracts and security middleware.
- XGBoost supervised fraud classifier.
- PyTorch AutoEncoder anomaly detector.
- NetworkX graph analytics using degree centrality, PageRank, approximate betweenness and community detection.
- Classical RBF-SVM benchmark.
- Four-qubit fidelity-kernel SVM simulator benchmark.
- Core and full logistic stacking meta-learners.
- Random Forest fraud-category classifier.
- Adaptive OTP, biometric, customer confirmation and freeze policy.
- SQLite investigation case management and audit log.
- Analyst TP/FP feedback queue.
- Population Stability Index drift monitoring.
- Optional Redis/Kafka/PostgreSQL scale-out profile.

## 4. Evaluation

{metric_table()}

## 5. Business impact demonstrated by the prototype

- Safe transactions can use a no-friction fast path.
- Medium-risk activity requests OTP instead of immediately blocking.
- High-risk activity requests biometric verification.
- Critical authentication or behaviour failures cause containment.
- Investigators receive a category, evidence list, timeline and case record.
- Feedback is retained for supervised retraining rather than disappearing in a dashboard.

## 6. Scientific honesty

The quantum benchmark runs on locally simulated statevectors. It does not prove quantum advantage. The graph model is structural/cached and is not presented as GraphSAGE or GAT. Compliance references describe design alignment and do not claim certification. External PaySim and Kaggle adapters are provided, but those datasets are not falsely claimed as bundled training data.
""")

write("02_DATASET_AND_TRAINING_REPORT.md", f"""
# Dataset and Training Report

## Included dataset

- Name: **{dataset['name']}**.
- Basis: {dataset['basis']}.
- Rows: {dataset['rows']:,}.
- Fraud rows: {dataset['fraud_rows']:,}.
- Fraud ratio: {pct(dataset['fraud_rate'], 2)}.
- Training rows: {dataset['train_rows']:,}.
- Validation rows: {dataset['validation_rows']:,}.
- Untouched test rows: {dataset['test_rows']:,}.

## Class imbalance handling

{dataset['class_imbalance_strategy']}.

No OTP result, biometric result or customer confirmation is used as a classifier training feature. These are post-score identity signals, preventing target leakage.

## Cold-start handling

Customers with less than 30 days of account history, or without a personal spending baseline, use a median peer-group baseline based on age group, income bracket and account type. The response discloses whether the baseline came from customer history or a peer group and includes a confidence value.

## External benchmark support

The code includes schema adapters for:

- PaySim.
- Kaggle Credit Card Fraud.

The CSV files are not included. See `data/external/README.md` and `ml_pipeline/dataset_adapters.py`.

## Reproducibility

```bash
python -m ml_pipeline.train_models
pytest -q
```

The training script regenerates data, retrains every model, recreates metrics, feature importance, graph cache, peer profiles and drift baselines.
""")

write("03_MODEL_EVALUATION_REPORT.md", f"""
# Model Evaluation Report

## Test-set results

{metric_table()}

## Final confusion matrix

- True negatives: {final_cm['tn']}.
- False positives: {final_cm['fp']}.
- False negatives: {final_cm['fn']}.
- True positives: {final_cm['tp']}.

![Confusion matrix](assets/confusion_matrix.png)

## Interpretation

The final shadow ensemble records the strongest F1 among the included candidates while maintaining a low false-positive rate. It does not dominate every individual model on every metric: the high-recall SVM/quantum models deliberately flag more normal transactions, while XGBoost retains a slightly different ranking profile. The stacking design therefore optimises balanced operational utility rather than presenting a misleading universal-win claim.

![Model F1 comparison](assets/model_f1_comparison.png)

## Learned fusion

Method: **{METRICS['fusion_design']['method']}**.

- Core order: {', '.join(METRICS['fusion_design']['core_order'])}.
- Full order: {', '.join(METRICS['fusion_design']['full_order'])}.
- Quantum shadow invocation on test: {pct(METRICS['fusion_design']['shadow_invocation_rate'])}.

![Fusion weights](assets/fusion_weights.png)

## Latency disclosure

- Local classical benchmark: {latency['measured_local_classical_ms_per_transaction']:.3f} ms/transaction.
- Local full benchmark including quantum: {latency['measured_local_with_quantum_ms_per_transaction']:.3f} ms/transaction.
- Disclosure: {latency['disclosure']}

These are single-process local measurements, not production throughput claims.
""")

write("04_QUANTUM_BENCHMARK_REPORT.md", f"""
# Quantum Benchmark Report

## Why quantum is included

The four selected classical fraud features are mapped into a four-qubit statevector feature space. The fidelity kernel measures pairwise similarity in that mapped Hilbert space and feeds a precomputed-kernel SVM. The experiment tests whether this non-linear representation helps separate ambiguous fraud patterns.

## Same-feature comparison

| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Classical RBF-SVM | {pct(classical['precision'])} | {pct(classical['recall'])} | {pct(classical['f1'])} | {pct(classical['pr_auc'])} | {pct(classical['roc_auc'])} | {pct(classical['false_positive_rate'], 2)} |
| Quantum fidelity kernel | {pct(quantum['precision'])} | {pct(quantum['recall'])} | {pct(quantum['f1'])} | {pct(quantum['pr_auc'])} | {pct(quantum['roc_auc'])} | {pct(quantum['false_positive_rate'], 2)} |

## Deployment decision

QSVC is not placed in the default synchronous path. It runs only when:

- XGBoost and AutoEncoder disagree materially.
- The core score lies in an ambiguity band.
- The transaction is very high value.

This preserves the research novelty while controlling latency and avoiding a false quantum-advantage claim.
""")

write("05_GRAPH_AI_AND_SCALABILITY_REPORT.md", f"""
# Graph AI and Scalability Report

## Implemented graph methods

- Degree centrality.
- PageRank.
- Approximate betweenness centrality.
- Louvain community detection with greedy-modularity fallback.
- Shared-device concentration.
- Merchant-user/device concentration.
- Community concentration risk.

The graph is constructed from user-device, user-merchant and device-merchant relationships. Features are precomputed during training and stored in `trained_models/graph_context.joblib`.

## Live latency design

The payment path does not execute a live multi-hop graph traversal. It performs a constant-time lookup from the precomputed context. If `REDIS_URL` is configured, entity values are cached in Redis; otherwise the project uses the bundled in-memory context.

## Optional scale profile

`docker-compose.enterprise.yml` provides:

- Redis for graph and feature cache.
- Redpanda as a Kafka-compatible event stream.
- PostgreSQL for production-oriented persistence migration.

This profile is optional and is not required for the local hackathon demo.
""")

write("06_SECURITY_AND_COMPLIANCE_REPORT.md", """
# Security and Compliance Design Report

## Implemented prototype controls

- Strict Pydantic validation and numeric bounds.
- CORS allow-list.
- Request IDs and security response headers.
- No-store responses for sensitive scoring output.
- In-memory demo rate limiting.
- SQLite audit events for scores, cases and analyst feedback.
- Authentication results excluded from training features.
- LLM/report layer prohibited from making the security decision.

## Design-alignment references

- RBI fraud-risk governance: alerting, investigation cases, audit trail and customer/admin notification concepts.
- PCI DSS principles: do not store card secrets, use TLS at deployment, minimise retained data and isolate payment identifiers.
- India DPDP Act and GDPR principles: purpose limitation, data minimisation, retention control and traceable processing.
- OWASP API Security: schema validation, allow-listing, headers, rate limits and auditability.
- Post-quantum roadmap: ML-KEM/ML-DSA migration is future scope and is separate from the QSVC experiment.

## Mandatory disclaimer

This is a hackathon prototype. It has not been assessed, audited or certified by a bank, RBI, PCI council, data-protection authority or independent security laboratory.
""")

write("07_TEST_VALIDATION_REPORT.md", f"""
# Test and Business-Rule Validation Report

## Automated coverage

- API health and model loading.
- Normal fast-path approval.
- New-account peer-group cold start.
- Critical attack containment and case creation.
- Architecture/limitation disclosures.
- Drift and compliance endpoints.
- Investigator assignment and feedback flow.
- All {len(CASES)} supplied business scenarios.

## Supplied scenario result contract

| # | Scenario | Expected decision |
|---:|---|---|
""" + "\n".join(f"| {index} | {case['name']} | {case['expected_decision'].replace('_', ' ')} |" for index, case in enumerate(CASES, 1)) + """

## Command

```bash
pytest -q
```

The generated `test-results.txt` records the final execution output.
""")

write("08_HACKATHON_DEMO_SCRIPT.md", """
# Five-Minute Winning Demo Script

## Opening — 20 seconds

“Banks face two failures at the same time: sophisticated fraud is missed, while genuine customers are blocked. Quantum Bank answers one question: how do we detect fraud in real time while keeping genuine users unblocked?”

## Scenario 1 — normal payment

1. Open **Live Demo**.
2. Select **Normal**.
3. Run the transaction.
4. Point out the customer-history baseline, low rule score, classical agreement, skipped quantum layer and immediate approval.

## Scenario 2 — medium risk

1. Select **OTP case**.
2. Show repeated PIN attempts/new device.
3. Show the visible model scores and fusion weights.
4. Point to `OTP REQUIRED` rather than a hard block.

## Scenario 3 — coordinated attack

1. Select **Attack**.
2. Highlight high amount, impossible travel, unknown device, velocity, failed PIN, failed OTP and failed biometric.
3. Show quantum shadow invocation reason.
4. Show the fraud category and evidence report.
5. Open **Cases**, assign the generated case, add a note and mark it True Fraud.
6. Open **Monitoring** and show the feedback queue, drift status, latency budgets and compliance disclaimer.

## Metrics close

Show the model comparison page and state the measured final precision, recall, F1, false-positive rate and confusion matrix. Explain that the quantum benchmark is a conditional research layer, not the source of all accuracy.

## Final line

“Quantum Bank is not another fraud classifier. It is a measurable prevention and investigation workflow that protects customers, supports analysts and can evolve with feedback.”
""")

write("09_JUDGE_QA.md", f"""
# Judge Questions and Defensible Answers

## Which dataset did you use?

The bundled model uses {dataset['name']}: {dataset['uploaded_rows_retained']:,} uploaded MVP records plus {dataset['augmented_rows']:,} controlled records derived from the supplied banking rules. PaySim and Kaggle adapters are included, but those CSVs are not bundled or falsely claimed as training inputs.

## How did you handle class imbalance?

Stratified splits, class-weighted classifiers, fraud-enriched SVM/quantum benchmark samples and threshold selection that penalises false positives. No OTP or biometric outcome is used as a training label shortcut.

## Why quantum?

To compare a four-feature quantum fidelity kernel with a classical RBF kernel on the same information. QSVC is only a shadow validator for ambiguous/high-value cases. The project does not claim quantum advantage.

## How is risk fusion calculated?

Two logistic stacking models learn from component probabilities. The core uses XGBoost, AutoEncoder, graph risk and rules. The full shadow model adds classical SVM and quantum scores. The UI exposes the normalised coefficient weights.

## Does the ensemble beat every model?

It produces the best F1 and low false-positive rate in this experiment, but it does not dominate every metric. High-recall SVM models accept more false positives, and XGBoost has a strong ranking AUC. The design is optimised for operational balance, not a misleading blanket claim.

## How do new customers work?

A peer-group baseline is selected by age group, income bracket and account type until enough personal history exists. The source and confidence are returned with every decision.

## Is Graph AI real?

Yes. The training pipeline computes degree centrality, PageRank, approximate betweenness and communities, then trains a graph-risk classifier. Features are precomputed to avoid live graph latency.

## Can investigators act on alerts?

Yes. Cases support assignment, notes, status updates, TP/FP labels and closure. Feedback is stored for retraining.

## Is the solution compliant?

It is designed around relevant control concepts, but it is not certified. The UI and report state that clearly.
""")

trace_rows = [
    ("Performance metrics", "Implemented", "trained_models/metrics.json; reports/03_MODEL_EVALUATION_REPORT.md; Models UI"),
    ("Named dataset and imbalance handling", "Implemented truthfully", "reports/02_DATASET_AND_TRAINING_REPORT.md; ml_pipeline/dataset_adapters.py"),
    ("QSVC justification and SVM comparison", "Implemented", "reports/04_QUANTUM_BENCHMARK_REPORT.md; Models UI"),
    ("Cold-start peer baseline", "Implemented", "baseline_service.py; peer_profiles.json; Live Demo"),
    ("Fraud category classification", "Implemented/trained", "fraud_type_model.joblib; score response; Cases UI"),
    ("Case management", "Implemented", "SQLite service and Cases UI"),
    ("Graph latency/cache", "Implemented", "precomputed centrality/community context; optional Redis"),
    ("Focused business narrative", "Implemented", "Executive summary and dashboard hero"),
    ("Compliance/security", "Implemented as design alignment", "security middleware; compliance endpoint/report"),
    ("Live interactive demo", "Implemented", "Live Demo page with stage scores, timings and report"),
    ("Weighted stacking", "Implemented/trained", "core_fusion_model.joblib; risk_fusion_model.joblib"),
    ("Adaptive tiers", "Implemented", "0.30 / 0.75 / 0.90 policy with critical overrides"),
    ("LLM asynchronous path", "Implemented as async-ready deterministic default", "investigation_service.py; report timing excluded from decision"),
    ("Human feedback", "Implemented", "analyst_feedback table; /api/feedback; retraining queue"),
    ("Model drift", "Implemented", "PSI baseline and monitoring endpoint/UI"),
    ("Device fingerprinting", "Implemented input contract", "browser, OS, timezone, resolution and device ID fields"),
    ("Kafka/Redis scalability", "Optional scale profile", "docker-compose.enterprise.yml"),
]
write("10_REQUIREMENT_TRACEABILITY.md", "# Feedback-to-Implementation Traceability\n\n| Requested improvement | Status | Evidence |\n|---|---|---|\n" + "\n".join(f"| {a} | {b} | `{c}` |" for a,b,c in trace_rows))

write("11_LIMITATIONS_AND_ROADMAP.md", """
# Limitations and Roadmap

## Current limitations

- Synthetic/enriched dataset, not independently validated bank traffic.
- No production identity provider, real OTP gateway or biometric SDK.
- Local statevector quantum simulation, not quantum hardware.
- Structural graph classifier rather than a trained GNN such as GraphSAGE/GAT.
- SQLite demo persistence rather than production PostgreSQL deployment.
- No formal regulatory, PCI or penetration-test certification.
- Local latency benchmark rather than concurrency/load testing.

## Next validation gates

1. Benchmark on PaySim and Kaggle using the included adapters.
2. Calibrate thresholds on bank-specific loss functions and fraud prevalence.
3. Run temporal backtesting and adversarial scenario testing.
4. Add load tests for P95/P99 latency and failure recovery.
5. Replace demo SQLite with governed PostgreSQL and immutable audit storage.
6. Integrate real OTP/biometric providers through sandbox APIs.
7. Compare cached centrality features with GraphSAGE/GAT on a labelled relationship graph.
8. Add model registry approval, champion/challenger deployment and rollback.
9. Conduct privacy impact assessment, security review and regulatory mapping.
10. Evaluate ML-KEM/ML-DSA migration separately from quantum machine learning.
""")

write("12_DEPLOYMENT_AND_USER_GUIDE.md", """
# Deployment and User Guide

## Windows quick start

```bat
setup.bat
run-all.bat
```

Open:

- Dashboard: `http://localhost:5173`
- API documentation: `http://localhost:8000/docs`

## Linux/macOS quick start

```bash
bash scripts/setup-linux.sh
bash scripts/run-backend.sh
bash scripts/run-frontend.sh
```

## Retrain

```bash
python -m ml_pipeline.train_models
```

## Precompute graph context

```bash
python -m ml_pipeline.precompute_graph_features
```

## Export analyst feedback

```bash
python scripts/export_feedback.py
```

## Optional Redis/Kafka/PostgreSQL profile

```bash
docker compose -f docker-compose.enterprise.yml up -d
```

Set `REDIS_URL=redis://localhost:6379/0` before starting the backend to use Redis for graph entity cache entries.
""")

write("13_API_REFERENCE.md", """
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
""")

# Source review and machine-readable evidence
source_review = ROOT.parent / "Pasted markdown.md"
if source_review.exists():
    shutil.copy2(source_review, REPORTS / "SOURCE_MULTI_MODEL_REVIEW.md")
shutil.copy2(ROOT / "trained_models" / "metrics.json", REPORTS / "metrics.json")
shutil.copy2(ROOT / "trained_models" / "model_config.json", REPORTS / "model_config.json")
shutil.copy2(ROOT / "data" / "test_cases" / "business_test_cases.json", REPORTS / "business_test_cases.json")

# Single printable HTML report
sections = []
for filename in [
    "00_EXECUTIVE_SUMMARY.md", "01_FINAL_PROJECT_REPORT.md", "02_DATASET_AND_TRAINING_REPORT.md",
    "03_MODEL_EVALUATION_REPORT.md", "04_QUANTUM_BENCHMARK_REPORT.md", "05_GRAPH_AI_AND_SCALABILITY_REPORT.md",
    "06_SECURITY_AND_COMPLIANCE_REPORT.md", "07_TEST_VALIDATION_REPORT.md", "08_HACKATHON_DEMO_SCRIPT.md",
    "09_JUDGE_QA.md", "10_REQUIREMENT_TRACEABILITY.md", "11_LIMITATIONS_AND_ROADMAP.md",
]:
    text = (REPORTS / filename).read_text(encoding="utf-8")
    sections.append(f"<section><h1>{html.escape(filename.replace('_',' ').replace('.md',''))}</h1><pre>{html.escape(text)}</pre></section>")
html_report = f"""<!doctype html><html><head><meta charset='utf-8'><title>Quantum Bank Final Project Report</title><style>
body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f6fb;color:#182033;margin:0}}header{{background:#11192c;color:white;padding:38px}}main{{max-width:1050px;margin:auto;padding:24px}}section{{background:white;border:1px solid #dde3ee;border-radius:12px;padding:24px;margin:18px 0}}pre{{white-space:pre-wrap;font-family:Segoe UI,Arial,sans-serif;line-height:1.55}}h1{{color:#493cb0}}img{{max-width:100%}}@media print{{body{{background:white}}section{{break-inside:avoid;border:0}}}}</style></head><body><header><h1>Quantum Bank — Final Project Report</h1><p>Winning Edition v3 · Generated from trained artifacts and automated tests</p></header><main>{''.join(sections)}<section><h1>Evidence figures</h1><img src='assets/model_f1_comparison.png'><img src='assets/confusion_matrix.png'><img src='assets/fusion_weights.png'></section></main></body></html>"""
(REPORTS / "Quantum_Bank_Final_Project_Report.html").write_text(html_report, encoding="utf-8")
print(f"Generated {len(list(REPORTS.rglob('*')))} report files in {REPORTS}")
