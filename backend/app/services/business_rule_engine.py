from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class BusinessRuleEngine:
    thresholds: dict[str, float]

    def evaluate(self, payload: dict[str, Any], model_result: dict[str, Any]) -> dict[str, Any]:
        row = model_result["enriched_features"]
        score = float(model_result["fusion_score"])
        amount_ratio = float(row["amount_ratio"])
        pin_attempts = int(row["pin_attempts"])
        failed_attempts = int(row["failed_attempts"])
        transactions_1h = int(row["transactions_1h"])
        transactions_10min = int(row["transactions_10min"])
        impossible_travel = bool(int(row["impossible_travel"]))
        new_device = bool(int(row["new_device"]))
        high_amount = amount_ratio > 1.0
        very_high_amount = bool(int(row["very_high_amount_flag"]))
        high_merchant = float(row["merchant_risk"]) >= 0.75
        night = bool(int(row["night_transaction"]))
        velocity = transactions_1h > 5 or transactions_10min > 5
        severe_velocity = transactions_1h >= 12 or transactions_10min >= 10
        cold_start = bool(int(row.get("cold_start_flag", 0)))
        otp_status = str(payload.get("otp_status", "NOT_REQUIRED"))
        biometric_status = str(payload.get("biometric_status", "NOT_REQUIRED"))
        confirmation = str(payload.get("customer_confirmation", "NOT_REQUESTED"))

        evidence: list[dict[str, Any]] = []

        def add(code: str, severity: str, message: str, value: Any) -> None:
            evidence.append({"code": code, "severity": severity, "message": message, "value": value})

        if cold_start:
            add("COLD_START_PEER_BASELINE", "INFO", "Customer history was insufficient, so a matched peer-group spending baseline was used.", payload.get("peer_group"))
        if high_amount:
            add("AMOUNT_ABOVE_BASELINE", "HIGH" if very_high_amount else "MEDIUM", f"Amount is {amount_ratio:.1f}× the behavioural spending baseline.", round(amount_ratio, 2))
        if pin_attempts > 3:
            add("PIN_ATTEMPTS_EXCEEDED", "HIGH", "PIN attempts exceeded the allowed limit of three.", pin_attempts)
        if impossible_travel:
            add("IMPOSSIBLE_TRAVEL", "CRITICAL", "Distance and available travel time are physically implausible.", round(float(row["distance_km"]), 2))
        if new_device:
            add("UNTRUSTED_DEVICE", "MEDIUM", "The transaction originated from an unknown device fingerprint.", payload.get("device_id"))
        if velocity:
            add("VELOCITY_EXCEEDED", "CRITICAL" if severe_velocity else "HIGH", "Transaction frequency exceeded the configured safety limit.", transactions_1h)
        if high_merchant:
            add("HIGH_RISK_MERCHANT", "MEDIUM", "Merchant risk is above the safe threshold.", round(float(row["merchant_risk"]), 3))
        if night:
            add("UNUSUAL_HOUR", "MEDIUM", "Transaction occurred during an unusual activity window.", int(row["hour"]))
        if failed_attempts >= 2:
            add("AUTH_FAILURE_PATTERN", "HIGH", "Multiple authentication failures were observed.", failed_attempts)
        if model_result["shadow_invoked"]:
            add("QUANTUM_SHADOW_VALIDATION", "INFO", f"Quantum validation was invoked because of {model_result['shadow_reason']}.", model_result["components"].get("quantum"))

        hard_block_reason: str | None = None
        if otp_status in {"FAILED", "TIMEOUT"}:
            hard_block_reason = "OTP verification failed or timed out."
            add("OTP_NOT_VERIFIED", "CRITICAL", hard_block_reason, otp_status)
        if biometric_status == "FAILED":
            hard_block_reason = "Biometric verification failed."
            add("BIOMETRIC_FAILED", "CRITICAL", hard_block_reason, biometric_status)
        if impossible_travel and (new_device or float(row["ip_risk"]) >= 0.7):
            hard_block_reason = "Impossible travel combined with device or IP risk triggered a critical override."
        if severe_velocity and confirmation in {"DENIED", "NO_RESPONSE", "NOT_REQUESTED"}:
            hard_block_reason = "Severe transaction velocity triggered emergency containment."
        if score >= self.thresholds["critical"] and biometric_status != "VERIFIED":
            hard_block_reason = "Fused fraud risk exceeded the critical hard-block threshold."

        requires_confirmation = velocity and not severe_velocity
        requires_otp = (
            pin_attempts > 3 or high_amount or new_device or high_merchant or velocity
            or self.thresholds["medium"] <= score < self.thresholds["high"]
        )
        requires_biometric = (
            very_high_amount or impossible_travel or self.thresholds["high"] <= score < self.thresholds["critical"]
            or (new_device and high_amount)
        )
        normal_fast_path = (
            float(row["amount"]) <= float(row["avg_daily_spend"])
            and pin_attempts <= 3 and not new_device and not velocity and not high_merchant
            and not impossible_travel and score < self.thresholds["medium"]
        )

        if hard_block_reason:
            risk_level, decision, fraud_status, required = "CRITICAL", "BLOCK_AND_FREEZE", "FRAUD_SUSPECTED", []
        elif normal_fast_path:
            risk_level, decision, fraud_status, required = "NORMAL", "APPROVE", "NOT_FRAUDULENT", []
        elif requires_confirmation and confirmation not in {"CONFIRMED", "DENIED"}:
            risk_level, decision, fraud_status, required = "HIGH", "CUSTOMER_CONFIRMATION_REQUIRED", "PENDING_VERIFICATION", ["CUSTOMER_CONFIRMATION"]
        elif confirmation == "DENIED":
            risk_level, decision, fraud_status, required = "CRITICAL", "BLOCK_AND_FREEZE", "FRAUD_CONFIRMED_BY_CUSTOMER", []
        elif requires_otp and otp_status != "VERIFIED":
            risk_level = "HIGH" if requires_biometric else "MEDIUM"
            decision, fraud_status = "OTP_REQUIRED", "PENDING_VERIFICATION"
            required = ["OTP"] + (["BIOMETRIC"] if requires_biometric else [])
        elif requires_biometric and biometric_status != "VERIFIED":
            risk_level, decision, fraud_status, required = "HIGH", "BIOMETRIC_REQUIRED", "PENDING_VERIFICATION", ["BIOMETRIC"]
        else:
            risk_level = "HIGH" if requires_biometric or score >= self.thresholds["high"] else "MEDIUM"
            decision, fraud_status, required = "APPROVE_WITH_MONITORING", "VERIFIED_GENUINE_USER", []

        fraud_type = model_result["fraud_type"] if risk_level != "NORMAL" else "NO_FRAUD_PATTERN"
        fraud_type_confidence = float(model_result["fraud_type_confidence"]) if risk_level != "NORMAL" else 1.0
        actions = {
            "transaction_approved": decision in {"APPROVE", "APPROVE_WITH_MONITORING"},
            "transaction_blocked": decision == "BLOCK_AND_FREEZE",
            "account_frozen": decision == "BLOCK_AND_FREEZE",
            "notify_customer": decision != "APPROVE",
            "notify_admin": risk_level in {"HIGH", "CRITICAL"},
            "create_fraud_case": risk_level in {"HIGH", "CRITICAL"},
            "queue_feedback_review": risk_level in {"HIGH", "CRITICAL"},
        }
        return {
            "risk_score": score,
            "risk_level": risk_level,
            "decision": decision,
            "fraud_status": fraud_status,
            "fraud_type": fraud_type,
            "fraud_type_confidence": fraud_type_confidence,
            "required_authentication": required,
            "actions": actions,
            "evidence": evidence,
            "policy_tiers": {
                "auto_approve": "risk < 0.30 with no rule override",
                "otp": "0.30 <= risk < 0.75 or medium-risk rule",
                "biometric": "0.75 <= risk < 0.90 or high-value/high-risk rule",
                "hard_block": "risk >= 0.90 or critical authentication/behaviour override",
            },
            "policy_note": "Authentication evidence is evaluated after model scoring and is excluded from model training to avoid target leakage.",
        }
