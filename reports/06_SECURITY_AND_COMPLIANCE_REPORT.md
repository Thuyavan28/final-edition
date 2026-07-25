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
