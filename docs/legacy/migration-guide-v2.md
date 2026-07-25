# Migration from the Uploaded MVP

## Retained

- React and Vite frontend approach.
- FastAPI backend.
- Original 1,600-row dataset.
- XGBoost as the primary structured-data model.
- Local quantum simulation as an explicitly experimental component.
- Legacy model bundle and metrics for baseline comparison.

## Replaced

- One large `model_service.py` was separated into training, model registry, dashboard, business rules and investigation services.
- Isolation Forest was replaced by a trained neural AutoEncoder.
- Fixed weighted fusion was replaced by a trained logistic fusion model.
- Quantum expectation features plus logistic regression were replaced by a fidelity-kernel SVM.
- Simple low/medium/high thresholds were replaced by model bands plus adaptive authentication policy.

## Added

- Structural graph features and trained graph-risk model.
- Customer/device/merchant identifiers.
- OTP, biometric and customer-confirmation states.
- Critical security overrides and account-freeze decisions.
- Evidence timeline and investigation report.
- Fifteen automated business-rule scenarios.
- Source-aware stratified evaluation.
- Separate trained artifacts and model documentation.
