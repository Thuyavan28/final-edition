# Quantum Bank — Executive Summary

## Winning business question

**How do we detect fraud in real time while keeping genuine users unblocked?**

Quantum Bank answers this with a rule-first, multi-model fraud pipeline. XGBoost is the primary classifier, an AutoEncoder identifies novel behaviour, graph analytics identifies linked entities, a classical SVM provides the same-feature baseline for the quantum experiment, and a locally simulated quantum kernel runs only as a shadow validator for ambiguous or very-high-value cases. A two-stage stacking meta-learner produces the final model score. Authentication evidence is applied afterward by a deterministic policy engine.

## Measured prototype result

- Dataset: **QuantumBank Synthetic Banking Dataset v3**.
- Records: **6,000**, including **1,600 uploaded MVP records** and **4,400 controlled scenario records**.
- Fraud rate: **10.02%**.
- Final precision: **95.9%**.
- Final recall: **77.8%**.
- Final F1: **85.9%**.
- Final ROC-AUC: **96.8%**.
- False-positive rate: **0.37%**.
- Fraud-category classifier: **94.4% accuracy**, **89.2% macro-F1**.
- All **15 supplied business scenarios** are regression tested.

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
