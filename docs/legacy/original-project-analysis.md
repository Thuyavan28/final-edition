# Analysis of the Uploaded MVP

## Original implementation level

The uploaded project was a functional intermediate hackathon MVP. It contained a React dashboard, FastAPI API, 1,600-row synthetic dataset, XGBoost model, Isolation Forest anomaly detector, a NumPy circuit feature simulator, model metrics and a trained `model_bundle.joblib`.

## What the original model really did

1. Generated eight transaction features: amount, hour, new device, distance, ten-minute velocity, amount ratio, merchant risk and failed attempts.
2. Trained XGBoost as the primary supervised fraud classifier.
3. Trained Isolation Forest only on genuine training rows and converted its decision function into an anomaly score.
4. Scaled four features to `[0, π]`, passed them through a custom four-qubit NumPy statevector circuit, extracted eight expectation values, and trained logistic regression on those values.
5. Calculated a fixed weighted score: 65% XGBoost, 20% quantum-simulator output and 15% anomaly score.
6. Used fixed thresholds for low, medium and high risk.

## Original test metrics

The uploaded `metrics.json` reported:

- XGBoost: precision 37.5%, recall 60.0%, F1 46.15%, PR-AUC 39.06%.
- Quantum simulator: precision 12.0%, recall 60.0%, F1 20.0%, PR-AUC 44.63%.
- Isolation Forest: precision 8.11%, recall 60.0%, F1 14.29%.
- Weighted ensemble: precision 13.04%, recall 60.0%, F1 21.43%, PR-AUC 50.76%.

The weighted ensemble had a higher PR-AUC than XGBoost but substantially lower precision and F1 at its selected threshold. It therefore should not have been presented as automatically better.

## Missing or simulated elements

The following proposed modules were not implemented in the uploaded source:

- Neural AutoEncoder.
- GraphSAGE, GAT or any graph model.
- Qiskit QSVC, `ZZFeatureMap`, `FidelityQuantumKernel` or Aer.
- OTP timeout state machine.
- Biometric verification state machine.
- Customer confirmation workflow.
- Automatic account freeze service.
- Fraud case timeline and evidence object.
- LLM investigation integration.
- Model drift and analyst feedback loop.
- Database persistence.
- SHAP explanations.

## Rebuild decision

The advanced rebuild retains the uploaded data and legacy model artifact for comparison, but trains a new modular ensemble. Every advertised component is either implemented, explicitly marked as an approximation, or separated as an optional extension. This is more defensible in a hackathon evaluation than naming unimplemented components as complete.
