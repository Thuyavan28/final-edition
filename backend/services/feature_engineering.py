from __future__ import annotations

import math
from typing import Any


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def build_features(
    amount: float,
    avg_daily_spend: float,
    hour: int,
    new_device: bool,
    device_trust_score: float,
    distance_km: float,
    transactions_10min: int,
    transactions_1h: int,
    merchant_risk: float,
    failed_attempts: int,
    pin_attempts: int,
    account_age_days: int,
    session_risk: float,
    ip_risk: float,
    is_vpn: bool = False,
    is_trusted_device: bool = False,
    is_trusted_location: bool = False,
    **kwargs: Any,
) -> dict[str, float]:
    avg_daily_spend = max(avg_daily_spend, 1.0)
    amount_ratio = amount / avg_daily_spend
    cold_start_flag = 1 if account_age_days < 30 else 0
    amount_log = math.log1p(max(amount, 0))
    distance_log = math.log1p(max(distance_km, 0))
    night_transaction = 1 if (hour <= 4 or hour >= 23) else 0
    high_amount_flag = 1 if amount_ratio > 1.0 else 0
    very_high_amount_flag = 1 if (amount_ratio >= 10 or amount >= 100000) else 0
    velocity_risk = min(max((transactions_10min - 2) / 8, (transactions_1h - 5) / 15, 0), 1)
    pin_risk = min(max(failed_attempts / 5, (pin_attempts - 1) / 5, 0), 1)
    min_plausible_hours = distance_km / 850.0
    impossible_travel = 1 if (distance_km >= 500 and 24 < min_plausible_hours) else 0
    device_risk = min(0.65 * (1 if new_device else 0) + 0.35 * (1 - device_trust_score), 1)
    behavioral_risk = min(
        0.30 * min(max((amount_ratio - 1) / 10, 0), 1)
        + 0.20 * velocity_risk
        + 0.15 * pin_risk
        + 0.15 * device_risk
        + 0.10 * night_transaction
        + 0.10 * session_risk,
        1,
    )

    return {
        "amount": float(amount),
        "avg_daily_spend": float(avg_daily_spend),
        "hour": float(hour),
        "new_device": float(1 if new_device else 0),
        "device_trust_score": float(device_trust_score),
        "distance_km": float(distance_km),
        "travel_time_hours": float(kwargs.get("travel_time_hours", 24)),
        "transactions_10min": float(transactions_10min),
        "transactions_1h": float(transactions_1h),
        "amount_ratio": float(amount_ratio),
        "merchant_risk": float(merchant_risk),
        "failed_attempts": float(failed_attempts),
        "pin_attempts": float(pin_attempts),
        "account_age_days": float(account_age_days),
        "session_risk": float(0.8 if is_vpn else session_risk),
        "ip_risk": float(ip_risk),
        "cold_start_flag": float(cold_start_flag),
        "peer_baseline_used": float(kwargs.get("peer_baseline_used", 0)),
        "baseline_confidence": float(kwargs.get("baseline_confidence", 1.0)),
        "amount_log": float(amount_log),
        "distance_log": float(distance_log),
        "night_transaction": float(night_transaction),
        "high_amount_flag": float(high_amount_flag),
        "very_high_amount_flag": float(very_high_amount_flag),
        "velocity_risk": float(velocity_risk),
        "pin_risk": float(pin_risk),
        "impossible_travel": float(impossible_travel),
        "device_risk": float(device_risk),
        "behavioral_risk": float(behavioral_risk),
        "account_tenure_risk": float(min(1.0 - account_age_days / 3650.0, 1.0)),
        "online_channel_risk": float(kwargs.get("online_channel_risk", 0)),
        "transfer_channel_risk": float(kwargs.get("transfer_channel_risk", 1.0)),
        "cashout_channel_risk": float(kwargs.get("cashout_channel_risk", 0)),
        "merchant_category_risk": float(kwargs.get("merchant_category_risk", 0.2)),
        # v6 enhanced features
        "hour_sin": float(math.sin(hour * 2 * math.pi / 24.0)),
        "hour_cos": float(math.cos(hour * 2 * math.pi / 24.0)),
        "day_of_week": float(kwargs.get("day_of_week", 3)),
        "is_weekend": float(1 if kwargs.get("day_of_week", 3) in [5, 6] else 0),
        "amount_rolling_std": float(kwargs.get("amount_rolling_std", avg_daily_spend * 0.5)),
        "merchant_risk_tier": float(2 if merchant_risk >= 0.7 else (1 if merchant_risk >= 0.4 else 0)),
        "account_balance_ratio": float(min(amount / max(avg_daily_spend * 30, 1.0), 5.0)),
        "time_since_last_txn": float(min(max(kwargs.get("minutes_since_last_transaction", 60.0), 0.5), 1440)),
        "geo_distance_from_last": float(min(distance_km * (2.5 if new_device else 0.8), 15000)),
        "amount_zscore": float(kwargs.get("amount_zscore", 0.0)),
        "txn_frequency_24h": float(min(transactions_1h * 15, 500)),
        "velocity_delta": float(kwargs.get("velocity_delta", 0.0)),
        "risk_score_momentum": float(min(
            0.4 * velocity_risk + 0.3 * device_risk + 0.2 * pin_risk + 0.1 * night_transaction, 1.0
        )),
        # Graph features (defaults for runtime)
        "user_transaction_count": float(kwargs.get("user_transaction_count", 50)),
        "user_device_count": float(kwargs.get("user_device_count", 2)),
        "user_merchant_count": float(kwargs.get("user_merchant_count", 10)),
        "device_transaction_count": float(kwargs.get("device_transaction_count", 20)),
        "device_user_count": float(kwargs.get("device_user_count", 1)),
        "device_merchant_count": float(kwargs.get("device_merchant_count", 5)),
        "merchant_transaction_count": float(kwargs.get("merchant_transaction_count", 100)),
        "merchant_user_count": float(kwargs.get("merchant_user_count", 50)),
        "merchant_device_count": float(kwargs.get("merchant_device_count", 30)),
        "user_degree_centrality": float(kwargs.get("user_degree_centrality", 0.05)),
        "user_pagerank": float(kwargs.get("user_pagerank", 0.02)),
        "user_betweenness": float(kwargs.get("user_betweenness", 0.01)),
        "user_community_size": float(kwargs.get("user_community_size", 15)),
        "device_degree_centrality": float(kwargs.get("device_degree_centrality", 0.03)),
        "device_pagerank": float(kwargs.get("device_pagerank", 0.01)),
        "device_betweenness": float(kwargs.get("device_betweenness", 0.005)),
        "device_community_size": float(kwargs.get("device_community_size", 8)),
        "merchant_degree_centrality": float(kwargs.get("merchant_degree_centrality", 0.08)),
        "merchant_pagerank": float(kwargs.get("merchant_pagerank", 0.04)),
        "merchant_betweenness": float(kwargs.get("merchant_betweenness", 0.02)),
        "merchant_community_size": float(kwargs.get("merchant_community_size", 20)),
        "shared_device_risk": float(kwargs.get("shared_device_risk", 0.0)),
        "merchant_network_risk": float(kwargs.get("merchant_network_risk", 0.0)),
        "community_concentration_risk": float(kwargs.get("community_concentration_risk", 0.0)),
    }
