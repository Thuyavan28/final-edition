# Adaptive Security Rules

## Policy tiers

- **Below 30%:** approve when no deterministic risk override exists.
- **30% to below 75%:** request OTP or equivalent step-up verification.
- **75% to below 90%:** require biometric verification and administrator monitoring.
- **90% and above:** block/freeze unless a specifically verified safe policy path applies; authentication failure and critical behaviour overrides always contain the transaction.

## Deterministic overrides

- OTP failure or timeout → block and freeze.
- Biometric failure → block and freeze.
- Impossible travel combined with unknown device/high IP risk → block and freeze.
- Severe velocity (12+ per hour or 10+ per 10 minutes) without customer confirmation → block and freeze.
- Moderate velocity → customer confirmation.
- More than three PIN attempts → OTP escalation.
- New device/high-risk merchant/high amount → step-up authentication.

## Data separation

OTP, biometric and customer confirmation outcomes are not classifier training features. They are post-score identity evidence used by the policy engine, preventing target leakage.
