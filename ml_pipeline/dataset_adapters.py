"""Adapters for external fraud datasets.

The packaged trained artifacts use the included QuantumBank Synthetic Banking
Dataset v3. These adapters let evaluators map PaySim or the Kaggle Credit Card
Fraud dataset into a reproducible benchmark without pretending those files are
bundled in the ZIP.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def load_paysim(path: str | Path) -> pd.DataFrame:
    source = pd.read_csv(path)
    required = {"step", "type", "amount", "nameOrig", "nameDest", "isFraud"}
    missing = sorted(required - set(source.columns))
    if missing:
        raise ValueError(f"PaySim file is missing columns: {', '.join(missing)}")
    step = pd.to_numeric(source["step"], errors="coerce").fillna(0)
    amount = pd.to_numeric(source["amount"], errors="coerce").fillna(0).clip(lower=0)
    old_balance = pd.to_numeric(source.get("oldbalanceOrg", 0), errors="coerce").fillna(0)
    avg_spend = np.maximum(old_balance * 0.10, np.maximum(amount / 2, 500))
    frame = pd.DataFrame({
        "transaction_id": [f"PAYSIM-{i}" for i in range(len(source))],
        "user_id": source["nameOrig"].astype(str),
        "device_id": source["nameOrig"].astype(str).map(lambda value: f"DEV-{value}"),
        "merchant_id": source["nameDest"].astype(str),
        "timestamp": pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(step, unit="h"),
        "transaction_type": source["type"].astype(str),
        "merchant_category": source["type"].astype(str),
        "amount": amount,
        "avg_daily_spend": avg_spend,
        "hour": (step % 24).astype(int),
        "new_device": 0,
        "device_trust_score": 0.85,
        "distance_km": 0.0,
        "travel_time_hours": 24.0,
        "transactions_10min": 1,
        "transactions_1h": 2,
        "merchant_risk": np.where(source.get("isFlaggedFraud", 0).astype(int) == 1, 0.9, 0.2),
        "failed_attempts": 0,
        "pin_attempts": 1,
        "account_age_days": 365,
        "session_risk": 0.1,
        "ip_risk": 0.1,
        "home_city": "UNKNOWN",
        "transaction_city": "UNKNOWN",
        "is_fraud": source["isFraud"].astype(int),
        "scenario": "paysim_external",
        "data_source": "PaySim external adapter",
    })
    return frame


def load_kaggle_credit_card(path: str | Path) -> pd.DataFrame:
    source = pd.read_csv(path)
    required = {"Time", "Amount", "Class"}
    missing = sorted(required - set(source.columns))
    if missing:
        raise ValueError(f"Kaggle Credit Card file is missing columns: {', '.join(missing)}")
    time_seconds = pd.to_numeric(source["Time"], errors="coerce").fillna(0)
    amount = pd.to_numeric(source["Amount"], errors="coerce").fillna(0).clip(lower=0)
    frame = pd.DataFrame({
        "transaction_id": [f"KAGGLE-{i}" for i in range(len(source))],
        "user_id": [f"ANON-{i % 5000}" for i in range(len(source))],
        "device_id": [f"ANON-DEV-{i % 4000}" for i in range(len(source))],
        "merchant_id": [f"ANON-MER-{i % 2500}" for i in range(len(source))],
        "timestamp": pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(time_seconds, unit="s"),
        "transaction_type": "CARD",
        "merchant_category": "ANONYMISED",
        "amount": amount,
        "avg_daily_spend": np.maximum(amount.rolling(50, min_periods=1).median().fillna(2500), 500),
        "hour": ((time_seconds // 3600) % 24).astype(int),
        "new_device": 0,
        "device_trust_score": 0.85,
        "distance_km": 0.0,
        "travel_time_hours": 24.0,
        "transactions_10min": 1,
        "transactions_1h": 2,
        "merchant_risk": 0.2,
        "failed_attempts": 0,
        "pin_attempts": 1,
        "account_age_days": 365,
        "session_risk": 0.1,
        "ip_risk": 0.1,
        "home_city": "ANONYMISED",
        "transaction_city": "ANONYMISED",
        "is_fraud": source["Class"].astype(int),
        "scenario": "kaggle_credit_card_external",
        "data_source": "Kaggle Credit Card Fraud external adapter",
    })
    for column in [name for name in source.columns if name.startswith("V")]:
        frame[f"kaggle_{column.lower()}"] = pd.to_numeric(source[column], errors="coerce").fillna(0)
    return frame


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=["paysim", "kaggle"])
    parser.add_argument("input")
    parser.add_argument("output")
    args = parser.parse_args()
    frame = load_paysim(args.input) if args.dataset == "paysim" else load_kaggle_credit_card(args.input)
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame):,} mapped rows to {args.output}")


if __name__ == "__main__":
    main()
