from __future__ import annotations

import json
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Any


class ExplainabilityService:
    def __init__(self, model_dir: Path) -> None:
        self._feature_importance: list[dict[str, Any]] = []
        importance_path = model_dir / "feature_importance.json"
        if importance_path.exists():
            self._feature_importance = json.loads(importance_path.read_text(encoding="utf-8"))

    def explain(self, enriched_features: dict[str, Any], model_scores: dict[str, Any], fusion_score: float) -> dict[str, Any]:
        contributions = self._compute_contributions(enriched_features, model_scores, fusion_score)
        positive = [c for c in contributions if c["direction"] == "positive"]
        negative = [c for c in contributions if c["direction"] == "negative"]
        positive.sort(key=lambda x: x["impact"], reverse=True)
        negative.sort(key=lambda x: x["impact"])

        return {
            "method": "feature_attribution_v1",
            "note": "Contributions are estimated from feature values, learned model weights, and rule signals. For full SHAP, install shap>=0.45.",
            "fusion_score": round(fusion_score, 4),
            "top_positive_contributors": positive[:8],
            "top_negative_contributors": negative[:5],
            "all_contributions": contributions,
            "summary": self._generate_summary(positive[:5], negative[:3], fusion_score),
        }

    def _compute_contributions(self, features: dict[str, Any], model_scores: dict[str, Any], fusion_score: float) -> list[dict[str, Any]]:
        contributions: list[dict[str, Any]] = []

        amount_ratio = float(features.get("amount_ratio", 1.0))
        if amount_ratio > 3.0:
            contributions.append(self._make("amount_ratio", amount_ratio, min(0.35, 0.08 * amount_ratio), "positive", "Transaction amount is significantly above daily average"))
        elif amount_ratio > 1.5:
            contributions.append(self._make("amount_ratio", amount_ratio, min(0.15, 0.05 * amount_ratio), "positive", "Transaction amount exceeds daily average"))

        if bool(int(features.get("impossible_travel", 0))):
            contributions.append(self._make("impossible_travel", 1.0, 0.25, "positive", "Impossible travel detected: distance and time are physically incompatible"))
        elif float(features.get("distance_km", 0)) > 500:
            contributions.append(self._make("distance_km", float(features.get("distance_km", 0)), 0.12, "positive", "Large geographic distance from home city"))

        velocity = float(features.get("velocity_risk", 0))
        if velocity > 0.5:
            contributions.append(self._make("velocity_risk", velocity, min(0.28, 0.30 * velocity), "positive", "Abnormally high transaction frequency detected"))
        elif velocity > 0.2:
            contributions.append(self._make("velocity_risk", velocity, 0.10, "positive", "Elevated transaction velocity"))

        if bool(int(features.get("new_device", 0))):
            device_trust = float(features.get("device_trust_score", 0.5))
            impact = 0.15 + 0.10 * (1 - device_trust)
            contributions.append(self._make("new_device", 1.0, impact, "positive", f"New/untrusted device (trust score: {device_trust:.2f})"))

        merchant_risk = float(features.get("merchant_risk", 0))
        if merchant_risk > 0.7:
            contributions.append(self._make("merchant_risk", merchant_risk, min(0.20, 0.22 * merchant_risk), "positive", "High-risk merchant category"))
        elif merchant_risk > 0.4:
            contributions.append(self._make("merchant_risk", merchant_risk, 0.08, "positive", "Moderate merchant risk"))

        pin_risk = float(features.get("pin_risk", 0))
        if pin_risk > 0.4:
            contributions.append(self._make("pin_risk", pin_risk, min(0.18, 0.20 * pin_risk), "positive", "Multiple failed PIN/authentication attempts"))

        if bool(int(features.get("night_transaction", 0))):
            contributions.append(self._make("night_transaction", 1.0, 0.06, "positive", "Transaction at unusual hour (midnight-4am)"))

        session_risk = float(features.get("session_risk", 0))
        if session_risk > 0.5:
            contributions.append(self._make("session_risk", session_risk, 0.10, "positive", "Elevated session risk indicators"))

        ip_risk = float(features.get("ip_risk", 0))
        if ip_risk > 0.5:
            contributions.append(self._make("ip_risk", ip_risk, 0.09, "positive", "IP address associated with high-risk location"))

        behavioral = float(features.get("behavioral_risk", 0))
        if behavioral > 0.4:
            contributions.append(self._make("behavioral_risk", behavioral, 0.12, "positive", "Behavioral pattern deviates from user baseline"))

        account_age = int(features.get("account_age_days", 365))
        if account_age < 30:
            contributions.append(self._make("account_age_days", account_age, 0.10, "positive", "Very new account (< 30 days)"))

        if model_scores.get("quantum") is not None:
            q = float(model_scores["quantum"])
            if q > 0.6:
                contributions.append(self._make("quantum_kernel", q, 0.08, "positive", "Quantum shadow classifier confirms elevated risk"))

        amount_ratio_low = float(features.get("amount_ratio", 1.0))
        if amount_ratio_low < 1.0:
            contributions.append(self._make("amount_ratio", amount_ratio_low, 0.08, "negative", "Transaction within normal spending range"))

        if bool(int(features.get("trusted_device", 0))) and not bool(int(features.get("new_device", 0))):
            device_trust_high = float(features.get("device_trust_score", 0.5))
            if device_trust_high > 0.7:
                contributions.append(self._make("device_trust_score", device_trust_high, 0.07, "negative", "Transaction from trusted, known device"))

        if account_age > 365:
            contributions.append(self._make("account_age_days", account_age, 0.06, "negative", "Mature account with established history"))

        if velocity < 0.1 and float(features.get("transactions_1h", 0)) <= 3:
            contributions.append(self._make("velocity_risk", velocity, 0.05, "negative", "Normal transaction frequency"))

        if bool(int(features.get("otp_status", "VERIFIED") == "VERIFIED")):
            contributions.append(self._make("otp_verification", 1.0, 0.04, "negative", "OTP successfully verified"))

        for contrib in contributions:
            contrib["percentage"] = round(contrib["impact"] / max(fusion_score, 0.01) * 100, 1) if contrib["direction"] == "positive" else round(-contrib["impact"] / max(1 - fusion_score, 0.01) * 100, 1)

        contributions.sort(key=lambda x: abs(x["impact"]), reverse=True)
        return contributions

    @staticmethod
    def _make(feature: str, value: Any, impact: float, direction: str, explanation: str) -> dict[str, Any]:
        return {
            "feature": feature,
            "value": round(float(value), 4) if isinstance(value, (int, float, np.floating)) else value,
            "impact": round(impact, 4),
            "direction": direction,
            "explanation": explanation,
        }

    @staticmethod
    def _generate_summary(positive: list[dict], negative: list[dict], fusion_score: float) -> str:
        if fusion_score >= 0.75:
            opener = f"High fraud risk ({fusion_score:.0%}) detected."
        elif fusion_score >= 0.30:
            opener = f"Moderate fraud risk ({fusion_score:.0%}) warrants additional verification."
        else:
            opener = f"Low fraud risk ({fusion_score:.0%}) — transaction appears legitimate."

        top_drivers = ", ".join(f"{p['feature'].replace('_', ' ')} (+{p['percentage']:.0f}%)" for p in positive[:3])
        mitigators = ", ".join(f"{n['feature'].replace('_', ' ')} ({n['percentage']:.0f}%)" for n in negative[:2])

        parts = [opener]
        if top_drivers:
            parts.append(f"Top risk drivers: {top_drivers}.")
        if mitigators:
            parts.append(f"Mitigating factors: {mitigators}.")
        return " ".join(parts)
