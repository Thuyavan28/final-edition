# Quantum Benchmark Report

## Why quantum is included

The four selected classical fraud features are mapped into a four-qubit statevector feature space. The fidelity kernel measures pairwise similarity in that mapped Hilbert space and feeds a precomputed-kernel SVM. The experiment tests whether this non-linear representation helps separate ambiguous fraud patterns.

## Same-feature comparison

| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Classical RBF-SVM | 48.3% | 92.2% | 63.4% | 67.8% | 93.2% | 10.99% |
| Quantum fidelity kernel | 43.7% | 88.9% | 58.6% | 57.0% | 93.2% | 12.72% |

## Deployment decision

QSVC is not placed in the default synchronous path. It runs only when:

- XGBoost and AutoEncoder disagree materially.
- The core score lies in an ambiguity band.
- The transaction is very high value.

This preserves the research novelty while controlling latency and avoiding a false quantum-advantage claim.
