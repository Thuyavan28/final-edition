# Training Report

- Trained at: 2026-07-24T17:33:05.273843+00:00
- Total rows: 6000
- Uploaded rows retained: 1600
- Business-rule augmented rows: 4400
- Fraud rate: 10.02%
- Final threshold: 0.7450

## Test-set metrics

| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Xgboost | 0.929 | 0.868 | 0.898 | 0.919 | 0.966 |
| Autoencoder | 0.732 | 0.780 | 0.755 | 0.778 | 0.935 |
| Graph | 0.432 | 0.835 | 0.569 | 0.681 | 0.915 |
| Quantum | 0.514 | 0.813 | 0.630 | 0.534 | 0.924 |
| Rules | 0.911 | 0.791 | 0.847 | 0.886 | 0.960 |
| Fusion | 0.897 | 0.857 | 0.876 | 0.887 | 0.973 |

## Technical interpretation

The final score is not a simple average. A logistic risk-fusion model combines the five component scores. Authentication outcomes are handled after scoring by the deterministic security engine so OTP and biometrics do not leak into model training.

The quantum model is a trained fidelity-kernel SVM using locally simulated four-qubit statevectors. It is a valid experiment but does not demonstrate quantum advantage or production quantum hardware.

The graph model uses structural relationship features such as shared-device and merchant-network concentration. It is not a GraphSAGE/GAT neural network; that distinction is intentional and documented.