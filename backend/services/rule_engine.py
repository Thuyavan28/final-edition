from __future__ import annotations

from typing import Any


def evaluate_business_rules(features: dict[str, Any], account_data: dict[str, Any]) -> dict[str, Any]:
    amount = float(features.get("amount", 0))
    avg_daily_spend = float(features.get("avg_daily_spend", 1))
    amount_ratio = amount / max(avg_daily_spend, 1)
    is_trusted_device = bool(features.get("is_trusted_device", False))
    is_trusted_location = bool(features.get("is_trusted_location", False))
    is_night = bool(features.get("night_transaction", False))
    merchant_risk = float(features.get("merchant_risk", 0.2))
    velocity = int(features.get("transactions_10min", 1))
    pin_attempts = int(features.get("pin_attempts", 0))
    failed_attempts = int(features.get("failed_attempts", 0))
    impossible_travel = bool(features.get("impossible_travel", False))
    new_device = bool(features.get("new_device", False))
    amount_val = float(features.get("amount", 0))
    distance_km = float(features.get("distance_km", 0))
    hour = int(features.get("hour", 12))
    ip_risk = float(features.get("ip_risk", 0.1))
    is_vpn = bool(features.get("is_vpn", False))

    evidence: list[str] = []

    fast_approve = (
        amount_ratio <= 1.5
        and is_trusted_device
        and is_trusted_location
        and pin_attempts == 0
        and not is_night
        and merchant_risk < 0.3
        and velocity < 3
    )

    force_high_risk = (
        pin_attempts >= 2
        or impossible_travel
        or (is_night and new_device and amount_val > 50000)
    )

    rule_score_val = 0.0
    if amount_ratio > 1.5:
        rule_score_val += min(0.35, 0.08 * amount_ratio)
        evidence.append(f"Amount {amount_ratio:.1f}x above daily average")
    if impossible_travel:
        rule_score_val += 0.25
        evidence.append(f"Impossible travel: {distance_km:.0f}km from home")
    if new_device:
        rule_score_val += 0.15
        evidence.append("Transaction from unknown device")
    if velocity > 3:
        rule_score_val += min(0.28, 0.30 * velocity / 10)
        evidence.append(f"High velocity: {velocity} transactions in 10min")
    if pin_attempts > 0:
        rule_score_val += min(0.18, 0.20 * pin_attempts / 4)
        evidence.append(f"Failed PIN attempts: {pin_attempts}")
    if is_night:
        rule_score_val += 0.06
        evidence.append(f"Night transaction at hour {hour}")
    if merchant_risk > 0.5:
        rule_score_val += min(0.20, 0.22 * merchant_risk)
        evidence.append(f"High merchant risk: {merchant_risk:.2f}")
    if is_vpn or ip_risk > 0.5:
        rule_score_val += 0.10
        evidence.append(f"IP/VPN risk: {ip_risk:.2f}" + (" VPN detected" if is_vpn else ""))
    if failed_attempts >= 2:
        rule_score_val += 0.12
        evidence.append(f"Auth failure pattern: {failed_attempts} attempts")

    rule_score_val = min(rule_score_val, 1.0)

    return {
        "rule_score": round(rule_score_val, 4),
        "fast_approve": fast_approve,
        "force_high_risk": force_high_risk,
        "evidence": evidence,
    }
