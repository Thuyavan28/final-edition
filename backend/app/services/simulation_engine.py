from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any


ATTACK_SCENARIOS: dict[str, dict[str, Any]] = {
    "account_takeover": {
        "name": "Account Takeover",
        "description": "Attacker gains access to a legitimate account and attempts a high-value transfer from an impossible location with a new device.",
        "category": "Identity Compromise",
        "base_payload": {
            "user_id": "USR-3201",
            "device_id": "DEV-ATTACKER-001",
            "merchant_id": "MER-TRANSFER",
            "transaction_type": "UPI",
            "merchant_category": "Bank Transfer",
            "home_city": "Mumbai",
            "transaction_city": "London",
            "amount": 85000,
            "avg_daily_spend": 3200,
            "hour": 3,
            "trusted_device": False,
            "new_device": 1,
            "device_trust_score": 0.05,
            "distance_km": 7200,
            "travel_time_hours": 2.5,
            "transactions_10min": 1,
            "transactions_1h": 2,
            "merchant_risk": 0.3,
            "failed_attempts": 3,
            "pin_attempts": 5,
            "account_age_days": 820,
            "session_risk": 0.8,
            "ip_risk": 0.85,
            "age_group": "26-35",
            "income_bracket": "MIDDLE",
            "account_type": "SAVINGS",
            "browser_fingerprint": "attacker-chrome-114",
            "operating_system": "Windows",
            "timezone": "Europe/London",
            "screen_resolution": "1920x1080",
            "otp_status": "FAILED",
            "biometric_status": "NOT_REQUIRED",
            "customer_confirmation": "NO_RESPONSE",
        },
    },
    "impossible_travel": {
        "name": "Impossible Travel",
        "description": "Two transactions from the same user in distant cities within an impossibly short time window.",
        "category": "Location Anomaly",
        "base_payload": {
            "user_id": "USR-1455",
            "device_id": "DEV-1455-B",
            "merchant_id": "MER-RETAIL-42",
            "transaction_type": "CARD_PRESENT",
            "merchant_category": "Retail",
            "home_city": "Delhi",
            "transaction_city": "Singapore",
            "amount": 12500,
            "avg_daily_spend": 4100,
            "hour": 14,
            "trusted_device": False,
            "new_device": 1,
            "device_trust_score": 0.15,
            "distance_km": 4150,
            "travel_time_hours": 1.2,
            "transactions_10min": 2,
            "transactions_1h": 3,
            "merchant_risk": 0.2,
            "failed_attempts": 0,
            "pin_attempts": 1,
            "account_age_days": 1450,
            "session_risk": 0.6,
            "ip_risk": 0.7,
            "age_group": "36-50",
            "income_bracket": "UPPER_MIDDLE",
            "account_type": "SALARY",
            "browser_fingerprint": "safari-ios-17",
            "operating_system": "iOS",
            "timezone": "Asia/Singapore",
            "screen_resolution": "1179x2556",
            "otp_status": "PENDING",
            "biometric_status": "NOT_REQUIRED",
            "customer_confirmation": "NO_RESPONSE",
        },
    },
    "velocity_fraud": {
        "name": "Velocity Fraud",
        "description": "Rapid-fire micro-transactions across multiple merchants in a short window, typical of card testing or credential stuffing.",
        "category": "Velocity Attack",
        "base_payload": {
            "user_id": "USR-0892",
            "device_id": "DEV-0892-C",
            "merchant_id": "MER-ELEC-99",
            "transaction_type": "CARD_NOT_PRESENT",
            "merchant_category": "Electronics",
            "home_city": "Bangalore",
            "transaction_city": "Bangalore",
            "amount": 2800,
            "avg_daily_spend": 1800,
            "hour": 22,
            "trusted_device": False,
            "new_device": 0,
            "device_trust_score": 0.4,
            "distance_km": 5,
            "travel_time_hours": 24,
            "transactions_10min": 12,
            "transactions_1h": 28,
            "merchant_risk": 0.55,
            "failed_attempts": 1,
            "pin_attempts": 2,
            "account_age_days": 340,
            "session_risk": 0.45,
            "ip_risk": 0.3,
            "age_group": "18-25",
            "income_bracket": "LOW",
            "account_type": "SAVINGS",
            "browser_fingerprint": "chrome-linux-120",
            "operating_system": "Linux",
            "timezone": "Asia/Kolkata",
            "screen_resolution": "1366x768",
            "otp_status": "VERIFIED",
            "biometric_status": "NOT_REQUIRED",
            "customer_confirmation": "CONFIRMED",
        },
    },
    "money_mule": {
        "name": "Money Mule Network",
        "description": "Suspicious flow pattern: multiple users funnel money through a shared device to a single merchant, indicating a mule network.",
        "category": "Fraud Ring",
        "base_payload": {
            "user_id": "USR-MULE-07",
            "device_id": "DEV-SHARED-MULE",
            "merchant_id": "MER-CRYPTO-01",
            "transaction_type": "UPI",
            "merchant_category": "Cryptocurrency Exchange",
            "home_city": "Chennai",
            "transaction_city": "Chennai",
            "amount": 45000,
            "avg_daily_spend": 2000,
            "hour": 11,
            "trusted_device": False,
            "new_device": 0,
            "device_trust_score": 0.2,
            "distance_km": 12,
            "travel_time_hours": 24,
            "transactions_10min": 3,
            "transactions_1h": 8,
            "merchant_risk": 0.85,
            "failed_attempts": 0,
            "pin_attempts": 1,
            "account_age_days": 28,
            "session_risk": 0.3,
            "ip_risk": 0.25,
            "age_group": "26-35",
            "income_bracket": "LOW",
            "account_type": "SAVINGS",
            "browser_fingerprint": "chrome-android-119",
            "operating_system": "Android",
            "timezone": "Asia/Kolkata",
            "screen_resolution": "1080x2340",
            "otp_status": "VERIFIED",
            "biometric_status": "VERIFIED",
            "customer_confirmation": "CONFIRMED",
        },
    },
    "high_risk_merchant": {
        "name": "High-Risk Merchant",
        "description": "Large transaction at a merchant category with historically high fraud rates, combined with unusual hour and moderate behavioral signals.",
        "category": "Merchant Risk",
        "base_payload": {
            "user_id": "USR-2100",
            "device_id": "DEV-2100-A",
            "merchant_id": "MER-GAMING-05",
            "transaction_type": "CARD_NOT_PRESENT",
            "merchant_category": "Online Gaming",
            "home_city": "Hyderabad",
            "transaction_city": "Hyderabad",
            "amount": 55000,
            "avg_daily_spend": 5500,
            "hour": 1,
            "trusted_device": True,
            "new_device": 0,
            "device_trust_score": 0.7,
            "distance_km": 3,
            "travel_time_hours": 24,
            "transactions_10min": 1,
            "transactions_1h": 2,
            "merchant_risk": 0.92,
            "failed_attempts": 0,
            "pin_attempts": 1,
            "account_age_days": 600,
            "session_risk": 0.35,
            "ip_risk": 0.15,
            "age_group": "18-25",
            "income_bracket": "MIDDLE",
            "account_type": "SAVINGS",
            "browser_fingerprint": "chrome-windows-121",
            "operating_system": "Windows",
            "timezone": "Asia/Kolkata",
            "screen_resolution": "2560x1440",
            "otp_status": "VERIFIED",
            "biometric_status": "NOT_REQUIRED",
            "customer_confirmation": "NO_RESPONSE",
        },
    },
    "night_large_transaction": {
        "name": "Night Large Transaction",
        "description": "Very high-value transaction at an unusual hour from a trusted device, testing the edge between genuine and suspicious.",
        "category": "Edge Case",
        "base_payload": {
            "user_id": "USR-0450",
            "device_id": "DEV-0450-A",
            "merchant_id": "MER-JEWEL-03",
            "transaction_type": "UPI",
            "merchant_category": "Jewelry",
            "home_city": "Pune",
            "transaction_city": "Pune",
            "amount": 180000,
            "avg_daily_spend": 8000,
            "hour": 2,
            "trusted_device": True,
            "new_device": 0,
            "device_trust_score": 0.9,
            "distance_km": 8,
            "travel_time_hours": 24,
            "transactions_10min": 1,
            "transactions_1h": 1,
            "merchant_risk": 0.4,
            "failed_attempts": 0,
            "pin_attempts": 1,
            "account_age_days": 2200,
            "session_risk": 0.1,
            "ip_risk": 0.1,
            "age_group": "51+",
            "income_bracket": "HIGH",
            "account_type": "CURRENT",
            "browser_fingerprint": "safari-macos-17",
            "operating_system": "macOS",
            "timezone": "Asia/Kolkata",
            "screen_resolution": "2560x1600",
            "otp_status": "VERIFIED",
            "biometric_status": "VERIFIED",
            "customer_confirmation": "NO_RESPONSE",
        },
    },
}


def get_scenarios() -> list[dict[str, str]]:
    return [
        {"id": key, "name": value["name"], "description": value["description"], "category": value["category"]}
        for key, value in ATTACK_SCENARIOS.items()
    ]


def build_attack_payload(scenario_id: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    if scenario_id not in ATTACK_SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario_id}. Available: {list(ATTACK_SCENARIOS.keys())}")
    payload = ATTACK_SCENARIOS[scenario_id]["base_payload"].copy()
    if overrides:
        payload.update(overrides)
    payload["transaction_id"] = f"SIM-{scenario_id.upper()}-{uuid.uuid4().hex[:8].upper()}"
    return payload


def run_simulation(
    scenario_id: str,
    overrides: dict[str, Any] | None,
    registry: Any,
    rules_engine: Any,
    baseline_service: Any,
    investigation_service: Any,
    device_fingerprint_service: Any,
) -> dict[str, Any]:
    payload = build_attack_payload(scenario_id, overrides)
    payload = device_fingerprint_service.enrich(payload)

    pipeline_steps: list[dict[str, Any]] = []

    step_start = time.perf_counter()
    payload = baseline_service.resolve(payload)
    step_ms = 1000 * (time.perf_counter() - step_start)
    pipeline_steps.append({
        "stage": "rules_filter",
        "name": "Business Rules Engine",
        "status": "completed",
        "ms": round(step_ms, 2),
        "detail": "Cold-start baseline resolved, peer-group lookup complete",
    })

    step_start = time.perf_counter()
    model_result = registry.score(payload)
    step_ms = 1000 * (time.perf_counter() - step_start)
    pipeline_steps.append({
        "stage": "model_scoring",
        "name": "ML Model Pipeline",
        "status": "completed",
        "ms": round(step_ms, 2),
        "detail": f"XGBoost={model_result['components']['xgboost']:.3f}, AutoEncoder={model_result['components']['autoencoder']:.3f}",
        "model_scores": model_result["components"],
    })

    if model_result["shadow_invoked"]:
        step_start = time.perf_counter()
        q_score = model_result["components"].get("quantum")
        step_ms_q = model_result["timings"].get("quantum_shadow_ms", 0)
        pipeline_steps.append({
            "stage": "quantum_shadow",
            "name": "Quantum Shadow Classifier",
            "status": "invoked",
            "ms": round(step_ms_q, 2),
            "detail": f"Shadow invoked: {model_result['shadow_reason']}. Quantum score={q_score:.3f}" if q_score else "Shadow invoked",
        })
    else:
        pipeline_steps.append({
            "stage": "quantum_shadow",
            "name": "Quantum Shadow Classifier",
            "status": "skipped",
            "ms": 0,
            "detail": f"Not invoked: classical models agreed. Reason: {model_result['shadow_reason']}",
        })

    step_start = time.perf_counter()
    assessment = rules_engine.evaluate(payload, model_result)
    step_ms = 1000 * (time.perf_counter() - step_start)
    pipeline_steps.append({
        "stage": "risk_fusion",
        "name": "Risk Fusion Meta-Learner",
        "status": "completed",
        "ms": round(step_ms, 2),
        "detail": f"Fusion score={model_result['fusion_score']:.3f}, Core={model_result['core_fusion_score']:.3f}",
    })

    pipeline_steps.append({
        "stage": "decision",
        "name": "Adaptive Decision Engine",
        "status": "completed",
        "ms": round(step_ms, 2),
        "detail": f"Decision: {assessment['decision']} | Fraud type: {assessment['fraud_type']}",
    })

    step_start = time.perf_counter()
    report = investigation_service.generate(payload, model_result, assessment)
    report_ms = 1000 * (time.perf_counter() - step_start)
    pipeline_steps.append({
        "stage": "investigation",
        "name": "Investigation Report",
        "status": "completed",
        "ms": round(report_ms, 2),
        "detail": f"Report generated by {report.get('engine', 'template')}",
    })

    scenario_meta = ATTACK_SCENARIOS.get(scenario_id, {})

    return {
        "scenario_id": scenario_id,
        "scenario_name": scenario_meta.get("name", scenario_id),
        "scenario_category": scenario_meta.get("category", "Unknown"),
        "payload_used": payload,
        "pipeline_steps": pipeline_steps,
        "final_fraud_score": model_result["fusion_score"],
        "core_fraud_score": model_result["core_fusion_score"],
        "model_scores": model_result["components"],
        "quantum_shadow": {"invoked": model_result["shadow_invoked"], "reason": model_result["shadow_reason"]},
        "decision": assessment["decision"],
        "fraud_type": assessment["fraud_type"],
        "fraud_type_confidence": assessment.get("fraud_type_confidence", 0),
        "risk_level": assessment["risk_level"],
        "evidence": assessment.get("evidence", []),
        "investigation_report": report,
        "total_pipeline_ms": round(sum(s["ms"] for s in pipeline_steps), 2),
    }
