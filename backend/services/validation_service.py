from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.transaction import Transaction
from backend.models.transaction_risk_detail import TransactionRiskDetail
from backend.models.fraud_case import FraudCase

FUSION_WEIGHTS = {"xgboost_score": 0.26, "autoencoder_score": 0.25, "graph_ai_score": 0.25, "quantum_score": 0.24}
BIAS = 0.0
RISK_BANDS = {"LOW": (0.0, 0.30), "MEDIUM": (0.30, 0.75), "HIGH": (0.75, 0.90), "CRITICAL": (0.90, 1.01)}
THRESHOLDS = [(0.90, "CRITICAL"), (0.75, "HIGH"), (0.30, "MEDIUM"), (0.0, "LOW")]


def _sigmoid(x: float) -> float:
    if x >= 0:
        return 1.0 / (1.0 + math.exp(-x))
    else:
        ex = math.exp(x)
        return ex / (1.0 + ex)


def _risk_tier(score: float) -> str:
    for t, name in THRESHOLDS:
        if score >= t:
            return name
    return "LOW"


def validate_components(rd: TransactionRiskDetail) -> dict[str, Any]:
    components = {}
    for field, weight in FUSION_WEIGHTS.items():
        val = getattr(rd, field, None)
        if val is None:
            components[field] = {"status": "MISSING", "score": None, "weight": weight, "error": "Score is None"}
        else:
            try:
                fval = float(val)
                if math.isnan(fval) or math.isinf(fval):
                    components[field] = {"status": "INVALID", "score": None, "weight": weight, "error": "NaN or Inf"}
                elif not (0.0 <= fval <= 1.0):
                    components[field] = {"status": "OUT_OF_RANGE", "score": fval, "weight": weight, "error": f"Score {fval} not in [0,1]"}
                else:
                    components[field] = {"status": "OK", "score": fval, "weight": weight, "error": None}
            except (TypeError, ValueError):
                components[field] = {"status": "INVALID", "score": None, "weight": weight, "error": f"Cannot convert to float: {val}"}
    if rd.quantum_score is not None and not rd.quantum_invoked:
        components["quantum_score"]["note"] = "Score present but quantum was not invoked"
    return components


def compute_fusion_breakdown(rd: TransactionRiskDetail) -> dict[str, Any]:
    rows = []
    pre_sigmoid = 0.0
    for field, weight in FUSION_WEIGHTS.items():
        val = getattr(rd, field, None)
        status = "OK"
        weighted = 0.0
        error = None
        if val is None:
            status = "MISSING"
            error = "Score not available"
        else:
            try:
                fval = float(val)
                if math.isnan(fval) or not (0.0 <= fval <= 1.0):
                    status = "FAILED"
                    error = f"Invalid score: {val}"
                else:
                    weighted = round(fval * weight, 6)
                    pre_sigmoid += weighted
            except (TypeError, ValueError):
                status = "FAILED"
                error = f"Cannot parse: {val}"
        if field == "quantum_score" and not rd.quantum_invoked:
            status = "NOT_INVOKED"
            weighted = 0.0
            error = None
        rows.append({"field": field, "score": float(val) if status == "OK" else None, "weight": weight, "weighted_contribution": weighted, "status": status, "error": error})
    pre_sigmoid += BIAS
    return {"components": rows, "bias": BIAS, "pre_sigmoid_sum": round(pre_sigmoid, 6), "final_risk_score": rd.core_fusion_score, "risk_tier": _risk_tier(rd.core_fusion_score), "quantum_invoked": rd.quantum_invoked, "quantum_reason": rd.quantum_reason}


def _compute_auc_roc(y_true: list[int], y_scores: list[float]) -> float:
    if len(set(y_true)) < 2:
        return 0.5
    n_pos = sum(y_true)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    pairs = list(zip(y_true, y_scores))
    pairs.sort(key=lambda x: x[1], reverse=True)
    tp = 0
    fp = 0
    tpr_list = [0.0]
    fpr_list = [0.0]
    for label, _ in pairs:
        if label == 1:
            tp += 1
        else:
            fp += 1
        tpr_list.append(tp / n_pos)
        fpr_list.append(fp / n_neg)
    auc = 0.0
    for i in range(1, len(tpr_list)):
        auc += (fpr_list[i] - fpr_list[i - 1]) * (tpr_list[i] + tpr_list[i - 1]) / 2.0
    return round(auc, 4)


def _compute_auc_pr(y_true: list[int], y_scores: list[float]) -> float:
    if len(set(y_true)) < 2:
        return 0.0
    n_pos = sum(y_true)
    if n_pos == 0:
        return 0.0
    pairs = list(zip(y_true, y_scores))
    pairs.sort(key=lambda x: x[1], reverse=True)
    tp = 0
    fp = 0
    fn = n_pos
    pr_list = []
    for label, _ in pairs:
        if label == 1:
            tp += 1
            fn -= 1
        else:
            fp += 1
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / n_pos if n_pos > 0 else 0
        pr_list.append((recall, precision))
    auc = 0.0
    for i in range(1, len(pr_list)):
        dr = pr_list[i][0] - pr_list[i - 1][0]
        auc += dr * pr_list[i][1]
    return round(auc, 4)


async def generate_validation_report(db: AsyncSession) -> dict[str, Any]:
    result = await db.execute(
        select(Transaction, TransactionRiskDetail)
        .join(TransactionRiskDetail, TransactionRiskDetail.transaction_id == Transaction.id)
    )
    rows = result.all()
    if not rows:
        return {"status": "NO_DATA", "message": "No transactions with risk details found"}

    y_true = []
    y_scores = []
    risk_band_counts = {band: {"total": 0, "fraud": 0} for band in RISK_BANDS}
    component_health = {f: {"ok": 0, "failed": 0, "missing": 0} for f in FUSION_WEIGHTS}
    disagreements = []
    daily_scores: dict[str, list[float]] = {}
    all_band_predictions = {band: {"tp": 0, "fp": 0, "tn": 0, "fn": 0} for band in RISK_BANDS}

    for txn, rd in rows:
        is_fraud = 1 if txn.fraud_case_id else 0
        score = rd.core_fusion_score
        band = txn.risk_tier or _risk_tier(score)
        y_true.append(is_fraud)
        y_scores.append(score)

        if band in risk_band_counts:
            risk_band_counts[band]["total"] += 1
            risk_band_counts[band]["fraud"] += is_fraud

        for f in FUSION_WEIGHTS:
            val = getattr(rd, f, None)
            if val is None:
                component_health[f]["missing"] += 1
            elif isinstance(val, float) and (math.isnan(val) or not (0.0 <= val <= 1.0)):
                component_health[f]["failed"] += 1
            else:
                component_health[f]["ok"] += 1

        rule_tier = _risk_tier(rd.rule_engine_score)
        if rule_tier != band:
            disagreements.append({
                "transaction_id": txn.transaction_id,
                "rule_tier": rule_tier,
                "fusion_tier": band,
                "rule_score": rd.rule_engine_score,
                "fusion_score": score,
                "decision": txn.decision,
            })

        if txn.initiated_at:
            day = txn.initiated_at.strftime("%Y-%m-%d")
            daily_scores.setdefault(day, []).append(score)

        for b_name in RISK_BANDS:
            if band == b_name:
                if is_fraud:
                    all_band_predictions[b_name]["tp"] += 1
                else:
                    all_band_predictions[b_name]["fp"] += 1
            else:
                if is_fraud:
                    all_band_predictions[b_name]["fn"] += 1
                else:
                    all_band_predictions[b_name]["tn"] += 1

    precision = 0.0
    recall = 0.0
    f1 = 0.0
    tp_total = sum(1 for t, s in zip(y_true, y_scores) if t == 1 and s >= 0.5)
    fp_total = sum(1 for t, s in zip(y_true, y_scores) if t == 0 and s >= 0.5)
    fn_total = sum(1 for t, s in zip(y_true, y_scores) if t == 1 and s < 0.5)
    if (tp_total + fp_total) > 0:
        precision = round(tp_total / (tp_total + fp_total), 4)
    if (tp_total + fn_total) > 0:
        recall = round(tp_total / (tp_total + fn_total), 4)
    if (precision + recall) > 0:
        f1 = round(2 * precision * recall / (precision + recall), 4)

    auc_roc = _compute_auc_roc(y_true, y_scores)
    auc_pr = _compute_auc_pr(y_true, y_scores)

    calibration_buckets = []
    for i in range(10):
        low = i / 10.0
        high = (i + 1) / 10.0
        bucket_true = [t for t, s in zip(y_true, y_scores) if low <= s < high]
        count = len(bucket_true)
        fraud_rate = round(sum(bucket_true) / count, 4) if count > 0 else 0.0
        mid = round((low + high) / 2, 2)
        expected = mid
        deviation = round(abs(fraud_rate - expected), 4) if count > 0 else 0.0
        calibration_buckets.append({"bucket": f"{int(low*100)}-{int(high*100)}%", "midpoint": mid, "count": count, "actual_fraud_rate": fraud_rate, "expected_rate": expected, "deviation": deviation, "flagged": deviation > 0.15 and count > 0})

    risk_band_metrics = {}
    for band, counts in risk_band_counts.items():
        total = counts["total"]
        fraud = counts["fraud"]
        if total > 0:
            fraud_rate = round(fraud / total, 4)
            band_tp = all_band_predictions[band]["tp"]
            band_fp = all_band_predictions[band]["fp"]
            band_p = round(band_tp / (band_tp + band_fp), 4) if (band_tp + band_fp) > 0 else 0
            risk_band_metrics[band] = {"total": total, "fraud": fraud, "fraud_rate": fraud_rate, "precision": band_p}

    daily_drift = []
    for day in sorted(daily_scores.keys()):
        scores = daily_scores[day]
        daily_drift.append({"date": day, "avg_risk": round(sum(scores) / len(scores), 4), "count": len(scores), "max": round(max(scores), 4), "min": round(min(scores), 4)})

    drift_alert = None
    if len(daily_drift) >= 3:
        recent = [d["avg_risk"] for d in daily_drift[-3:]]
        historical = [d["avg_risk"] for d in daily_drift[:-3]]
        hist_mean = sum(historical) / len(historical) if historical else 0
        hist_std = float(np.std(historical)) if len(historical) > 1 else 0.01
        recent_mean = sum(recent) / len(recent)
        if hist_std > 0 and abs(recent_mean - hist_mean) > 2 * hist_std:
            drift_alert = {"type": "DRIFT_DETECTED", "historical_mean": round(hist_mean, 4), "recent_mean": round(recent_mean, 4), "std_dev": round(hist_std, 4), "message": f"Average R score shifted from {hist_mean:.2%} to {recent_mean:.2%}"}

    return {
        "total_transactions": len(rows),
        "total_fraud": sum(y_true),
        "total_legitimate": len(y_true) - sum(y_true),
        "component_health": component_health,
        "binary_classification": {"precision": precision, "recall": recall, "f1_score": f1, "tp": tp_total, "fp": fp_total, "fn": fn_total, "tn": sum(1 for t, s in zip(y_true, y_scores) if t == 0 and s < 0.5)},
        "auc_roc": auc_roc,
        "auc_pr": auc_pr,
        "calibration": calibration_buckets,
        "risk_band_metrics": risk_band_metrics,
        "rule_vs_model_disagreements": {"total": len(disagreements), "samples": disagreements[:50]},
        "daily_drift": daily_drift,
        "drift_alert": drift_alert,
        "thresholds": {"low": "< 0.30", "medium": "0.30 - 0.75", "high": "0.75 - 0.90", "critical": ">= 0.90"},
    }
