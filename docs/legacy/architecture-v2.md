# System Architecture

## Runtime architecture

```text
React analyst dashboard
        │ REST/JSON
        ▼
FastAPI validation layer
        ▼
Feature engineering + historical graph context
        ├── XGBoost classifier
        ├── AutoEncoder anomaly detector
        ├── Structural graph-risk classifier
        ├── Four-qubit fidelity-kernel SVM
        └── Deterministic rule score
                  │
                  ▼
         Trained risk-fusion model
                  │
                  ▼
      Adaptive authentication policy
        ├── Direct approval
        ├── OTP verification
        ├── Biometric verification
        ├── Customer confirmation
        └── Block and freeze
                  │
        ┌─────────┴─────────┐
        ▼                   ▼
Investigation report   Dashboard/case alert
```

## Separation of responsibilities

- The ML layer estimates fraud probability from transaction, behavioural and relationship features.
- The business-rule layer enforces bank policy and critical overrides.
- The authentication layer uses OTP, biometric and customer confirmation outcomes after scoring.
- The explanation layer describes evidence but cannot alter the decision.
- The frontend displays model outputs and policy actions without retraining models.

## Current persistence

The rebuild uses CSV and trained artifact files to remain portable for a hackathon. A production version should replace this with PostgreSQL for transactions/cases, Redis or Kafka for event processing, an object store/model registry for artifacts, immutable audit logging, secrets management and role-based access control.
