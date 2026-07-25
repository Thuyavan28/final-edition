# Test and Business-Rule Validation Report

## Automated coverage

- API health and model loading.
- Normal fast-path approval.
- New-account peer-group cold start.
- Critical attack containment and case creation.
- Architecture/limitation disclosures.
- Drift and compliance endpoints.
- Investigator assignment and feedback flow.
- All 15 supplied business scenarios.

## Supplied scenario result contract

| # | Scenario | Expected decision |
|---:|---|---|
| 1 | Normal low-value transaction | APPROVE |
| 2 | Repeated PIN attempts with verified OTP | APPROVE WITH MONITORING |
| 3 | OTP failed | BLOCK AND FREEZE |
| 4 | OTP timeout | BLOCK AND FREEZE |
| 5 | Large verified transaction | APPROVE WITH MONITORING |
| 6 | Impossible travel critical override | BLOCK AND FREEZE |
| 7 | Biometric failed | BLOCK AND FREEZE |
| 8 | New device verified | APPROVE WITH MONITORING |
| 9 | High merchant risk verified | APPROVE WITH MONITORING |
| 10 | Severe transaction velocity | BLOCK AND FREEZE |
| 11 | Night large transaction verified | APPROVE WITH MONITORING |
| 12 | Every authentication and risk signal failed | BLOCK AND FREEZE |
| 13 | Trusted customer large purchase | APPROVE WITH MONITORING |
| 14 | Low amount severe velocity fraud | BLOCK AND FREEZE |
| 15 | Happy path | APPROVE |

## Command

```bash
pytest -q
```

The generated `test-results.txt` records the final execution output.
