# Quantum Bank Model Card — Winning Edition v3

## Intended use

Hackathon prototype for demonstrating explainable transaction fraud prevention and investigation. Not authorised for production banking decisions.

## Components

- XGBoost: primary structured-data classifier.
- PyTorch AutoEncoder: novel-behaviour anomaly score.
- Random Forest graph-risk model: precomputed centrality/community features.
- Classical RBF-SVM: same-feature quantum baseline.
- Four-qubit fidelity-kernel SVM: conditional shadow benchmark.
- Core/full logistic stacking: learned score fusion.
- Random Forest multiclass model: fraud category.
- Deterministic adaptive security policy: final action.

## Final test metrics

See `trained_models/metrics.json` and `reports/03_MODEL_EVALUATION_REPORT.md`.

## Main limitations

- Enriched synthetic dataset.
- No external bank validation.
- Quantum simulation only; no quantum advantage claim.
- Structural graph ML, not a graph neural network.
- Local benchmark, not production load testing.
- Compliance design alignment, not certification.
