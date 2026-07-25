# Winning Edition v3 Architecture

```text
Client / bank channel
       ↓
FastAPI validation + security headers + request ID
       ↓
Device fingerprint hash + customer/peer baseline
       ↓
Feature engineering + deterministic rules
       ↓
┌──────────────┬──────────────┬─────────────────────┬──────────────┐
│ XGBoost      │ AutoEncoder  │ Cached Graph Model  │ Classical SVM│
└──────────────┴──────────────┴─────────────────────┴──────────────┘
       ↓
Core logistic stacking meta-learner
       ↓
Quantum shadow trigger?
   No ────────────────┐
   Yes → four-qubit fidelity kernel SVM
                      ↓
             Full stacking meta-learner
                      ↓
             Fraud category classifier
                      ↓
Adaptive security: approve / OTP / biometric / confirmation / block & freeze
                      ↓
Report (outside decision budget) + case + feedback + monitoring
```

## Latency design

- Rule and classical components are synchronous.
- Graph metrics are precomputed at training/cache-refresh time.
- QSVC runs only for disagreement, ambiguity or very-high-value transactions.
- The report layer is generated after the transaction decision and never controls it.

## Optional enterprise topology

`docker-compose.enterprise.yml` provides Redis, Redpanda and PostgreSQL for a scale-out demonstration. The default local project uses in-memory graph context and SQLite for zero-configuration execution.
