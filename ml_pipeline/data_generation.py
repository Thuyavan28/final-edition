from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

CITIES = ["Chennai", "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Kochi", "Singapore", "London"]
CITY_DISTANCE = {
    ("Chennai", "Bengaluru"): 350,
    ("Chennai", "Mumbai"): 1330,
    ("Chennai", "Delhi"): 2180,
    ("Chennai", "Hyderabad"): 630,
    ("Chennai", "Kochi"): 690,
    ("Chennai", "Singapore"): 2900,
    ("Chennai", "London"): 8200,
}
SCENARIOS = [
    "normal",
    "high_amount_genuine",
    "new_device_genuine",
    "merchant_risk",
    "velocity_fraud",
    "account_takeover",
    "impossible_travel",
    "fraud_ring",
    "night_large",
    "synthetic_id_fraud",
    "card_not_present",
    "friendly_fraud",
    "account_mule",
]
SCENARIO_PROBABILITIES = [0.585, 0.07, 0.06, 0.05, 0.04, 0.04, 0.025, 0.025, 0.02, 0.03, 0.025, 0.015, 0.015]


def _distance(home: str, transaction_city: str, rng: np.random.Generator) -> float:
    if home == transaction_city:
        return float(rng.gamma(1.4, 8.0))
    direct = CITY_DISTANCE.get((home, transaction_city)) or CITY_DISTANCE.get((transaction_city, home))
    return float(direct or rng.uniform(300, 2500))


def _augment_original(original: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    data = original.copy()
    n = len(data)
    data["avg_daily_spend"] = (data["amount"] / data["amount_ratio"].replace(0, np.nan)).fillna(2500).clip(200, 80000)
    data["device_trust_score"] = np.where(data["new_device"].astype(int) == 1, rng.uniform(0.05, 0.45, n), rng.uniform(0.72, 1.0, n))
    data["travel_time_hours"] = np.where(data["distance_km"] > 500, rng.uniform(0.5, 8, n), rng.uniform(3, 72, n))
    data["transactions_1h"] = np.clip(data["transactions_10min"] + rng.poisson(2.2, n), 0, 30)
    data["pin_attempts"] = np.clip(data["failed_attempts"] + 1, 1, 10)
    data["account_age_days"] = rng.integers(20, 3500, n)
    data["session_risk"] = np.clip(0.1 + 0.45 * data["new_device"] + rng.beta(1.4, 7, n), 0, 1)
    data["ip_risk"] = np.clip(0.08 + data["distance_km"] / 6000 + rng.beta(1.2, 8, n), 0, 1)
    data["device_id"] = [f"DEV-{int(user.split('-')[-1])}-{int(new)}" for user, new in zip(data["user_id"], data["new_device"])]
    data["merchant_id"] = [f"MER-{category[:3].upper()}-{rng.integers(1, 80):03d}" for category in data["merchant_category"]]
    data["home_city"] = rng.choice(["Chennai", "Bengaluru", "Mumbai", "Hyderabad", "Delhi"], n)
    data["transaction_city"] = np.where(data["distance_km"] < 80, data["home_city"], rng.choice(CITIES, n))
    data["minutes_since_last_transaction"] = np.maximum(1, (60 / np.maximum(data["transactions_1h"], 1))).round(1)
    data["otp_status"] = "NOT_REQUIRED"
    data["biometric_status"] = "NOT_REQUIRED"
    data["scenario"] = "original_mvp"
    data["data_source"] = "uploaded_existing_dataset"
    return data


def generate_enhanced_dataset(original_path: Path, output_path: Path, rows: int = 6000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    original = _augment_original(pd.read_csv(original_path), seed=seed)
    extra_rows = max(rows - len(original), 0)
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)

    user_ids = [f"USR-{1000 + i}" for i in range(450)]
    home_by_user = {user: rng.choice(["Chennai", "Bengaluru", "Mumbai", "Hyderabad", "Delhi"]) for user in user_ids}
    avg_by_user = {user: float(np.clip(rng.lognormal(7.7, 0.65), 700, 65000)) for user in user_ids}
    account_age_by_user = {user: int(rng.integers(60, 4200)) for user in user_ids}
    ring_devices = [f"RING-DEV-{i:02d}" for i in range(18)]
    risky_merchants = [f"MER-RISK-{i:02d}" for i in range(24)]

    records: list[dict] = []
    for index in range(extra_rows):
        scenario = str(rng.choice(SCENARIOS, p=SCENARIO_PROBABILITIES))
        user = str(rng.choice(user_ids))
        home = str(home_by_user[user])
        avg = avg_by_user[user]
        timestamp = now - timedelta(seconds=int(rng.integers(0, 60 * 60 * 24 * 120)))
        hour = timestamp.hour
        transaction_city = home
        amount_ratio = float(np.clip(rng.lognormal(0.0, 0.45), 0.08, 2.2))
        new_device = int(rng.binomial(1, 0.07))
        trusted = float(rng.uniform(0.76, 1.0) if not new_device else rng.uniform(0.08, 0.5))
        distance = float(rng.gamma(1.4, 11))
        travel_time = float(rng.uniform(4, 72))
        tx10 = int(np.clip(rng.poisson(1.2), 0, 5))
        tx1h = int(np.clip(tx10 + rng.poisson(1.8), 0, 8))
        merchant_risk = float(np.clip(rng.beta(1.5, 7), 0.01, 0.7))
        failed_attempts = int(np.clip(rng.poisson(0.18), 0, 2))
        session_risk = float(np.clip(rng.beta(1.3, 8), 0, 1))
        ip_risk = float(np.clip(rng.beta(1.2, 9), 0, 1))
        is_fraud_probability = 0.004
        device_id = f"DEV-{user.split('-')[-1]}-{int(rng.integers(1, 4))}"
        merchant_id = f"MER-{int(rng.integers(1, 260)):03d}"
        otp_status = "NOT_REQUIRED"
        biometric_status = "NOT_REQUIRED"

        if scenario == "high_amount_genuine":
            amount_ratio = float(rng.uniform(8, 40))
            trusted = float(rng.uniform(0.85, 1))
            otp_status = "VERIFIED"
            biometric_status = "VERIFIED"
            is_fraud_probability = 0.015
        elif scenario == "new_device_genuine":
            new_device = 1
            trusted = float(rng.uniform(0.05, 0.35))
            amount_ratio = float(rng.uniform(0.2, 1.5))
            otp_status = "VERIFIED"
            biometric_status = "VERIFIED"
            session_risk = float(rng.uniform(0.25, 0.55))
            is_fraud_probability = 0.025
        elif scenario == "merchant_risk":
            merchant_risk = float(rng.uniform(0.78, 0.99))
            merchant_id = str(rng.choice(risky_merchants))
            otp_status = "VERIFIED"
            is_fraud_probability = 0.22
        elif scenario == "velocity_fraud":
            amount_ratio = float(rng.uniform(0.03, 0.5))
            tx10 = int(rng.integers(6, 18))
            tx1h = int(rng.integers(12, 32))
            session_risk = float(rng.uniform(0.65, 0.98))
            is_fraud_probability = 0.90
            otp_status = str(rng.choice(["FAILED", "TIMEOUT", "PENDING"], p=[0.45, 0.35, 0.2]))
        elif scenario == "account_takeover":
            new_device = 1
            trusted = float(rng.uniform(0.0, 0.18))
            amount_ratio = float(rng.uniform(3, 35))
            failed_attempts = int(rng.integers(3, 7))
            session_risk = float(rng.uniform(0.75, 1.0))
            ip_risk = float(rng.uniform(0.7, 1.0))
            otp_status = str(rng.choice(["FAILED", "TIMEOUT"], p=[0.65, 0.35]))
            biometric_status = "FAILED"
            is_fraud_probability = 0.98
        elif scenario == "impossible_travel":
            new_device = int(rng.binomial(1, 0.7))
            trusted = float(rng.uniform(0.0, 0.35))
            transaction_city = str(rng.choice([city for city in ["Singapore", "London", "Delhi", "Mumbai"] if city != home]))
            distance = _distance(home, transaction_city, rng)
            travel_time = float(rng.uniform(0.25, max(0.5, distance / 1500)))
            amount_ratio = float(rng.uniform(2, 30))
            ip_risk = float(rng.uniform(0.65, 1.0))
            is_fraud_probability = 0.94
            otp_status = str(rng.choice(["VERIFIED", "FAILED"], p=[0.25, 0.75]))
            biometric_status = str(rng.choice(["VERIFIED", "FAILED"], p=[0.2, 0.8]))
        elif scenario == "fraud_ring":
            device_id = str(rng.choice(ring_devices))
            merchant_id = str(rng.choice(risky_merchants))
            new_device = 1
            trusted = float(rng.uniform(0.0, 0.3))
            amount_ratio = float(rng.uniform(1.5, 18))
            merchant_risk = float(rng.uniform(0.75, 0.99))
            tx10 = int(rng.integers(3, 12))
            tx1h = int(rng.integers(8, 25))
            session_risk = float(rng.uniform(0.65, 1.0))
            is_fraud_probability = 0.93
        elif scenario == "night_large":
            hour = int(rng.choice([0, 1, 2, 3, 4, 23]))
            timestamp = timestamp.replace(hour=hour)
            amount_ratio = float(rng.uniform(5, 25))
            otp_status = "VERIFIED"
            biometric_status = "VERIFIED"
            is_fraud_probability = 0.28
        elif scenario == "synthetic_id_fraud":
            new_device = 1
            trusted = float(rng.uniform(0.02, 0.2))
            amount_ratio = float(rng.uniform(0.5, 3))
            merchant_risk = float(rng.uniform(0.1, 0.4))
            account_age_days_new = int(rng.integers(5, 30))
            failed_attempts = int(rng.integers(0, 1))
            ip_risk = float(rng.uniform(0.3, 0.7))
            session_risk = float(rng.uniform(0.4, 0.8))
            is_fraud_probability = 0.85
            otp_status = str(rng.choice(["VERIFIED", "FAILED"], p=[0.4, 0.6]))
        elif scenario == "card_not_present":
            amount_ratio = float(rng.uniform(2, 20))
            merchant_risk = float(rng.uniform(0.5, 0.95))
            session_risk = float(rng.uniform(0.5, 0.9))
            ip_risk = float(rng.uniform(0.4, 0.8))
            new_device = int(rng.binomial(1, 0.4))
            trusted = float(rng.uniform(0.1, 0.5) if new_device else rng.uniform(0.5, 0.8))
            is_fraud_probability = 0.75
            otp_status = str(rng.choice(["VERIFIED", "FAILED", "TIMEOUT"], p=[0.3, 0.5, 0.2]))
        elif scenario == "friendly_fraud":
            amount_ratio = float(rng.uniform(1, 5))
            merchant_risk = float(rng.uniform(0.1, 0.3))
            session_risk = float(rng.uniform(0.05, 0.2))
            ip_risk = float(rng.uniform(0.05, 0.15))
            new_device = 0
            trusted = float(rng.uniform(0.8, 1.0))
            is_fraud_probability = 0.40
            otp_status = "VERIFIED"
            biometric_status = "VERIFIED"
        elif scenario == "account_mule":
            amount_ratio = float(rng.uniform(0.3, 2))
            tx10 = int(rng.integers(2, 8))
            tx1h = int(rng.integers(6, 20))
            merchant_risk = float(rng.uniform(0.2, 0.6))
            session_risk = float(rng.uniform(0.2, 0.5))
            new_device = 0
            trusted = float(rng.uniform(0.7, 1.0))
            is_fraud_probability = 0.70
            otp_status = "VERIFIED"

        is_fraud = int(rng.random() < is_fraud_probability)
        amount = float(np.clip(avg * amount_ratio, 20, 500000))
        pin_attempts = int(failed_attempts + 1)
        if otp_status == "NOT_REQUIRED" and (pin_attempts > 3 or amount_ratio > 1 or new_device or merchant_risk > 0.75):
            otp_status = "VERIFIED" if not is_fraud else str(rng.choice(["FAILED", "TIMEOUT", "VERIFIED"], p=[0.45, 0.35, 0.2]))
        if biometric_status == "NOT_REQUIRED" and (amount_ratio >= 8 or distance >= 500):
            biometric_status = "VERIFIED" if not is_fraud else str(rng.choice(["FAILED", "VERIFIED"], p=[0.75, 0.25]))

        records.append(
            {
                "transaction_id": f"QTX-{200000 + index}",
                "user_id": user,
                "timestamp": timestamp.isoformat(),
                "transaction_type": str(rng.choice(["UPI", "Card", "Net Banking", "Wallet"], p=[0.48, 0.27, 0.17, 0.08])),
                "merchant_category": str(rng.choice(["Retail", "Food", "Travel", "Electronics", "Utilities", "Transfer"])),
                "merchant_id": merchant_id,
                "device_id": device_id,
                "home_city": home,
                "transaction_city": transaction_city,
                "amount": round(amount, 2),
                "avg_daily_spend": round(avg, 2),
                "hour": hour,
                "new_device": new_device,
                "device_trust_score": round(trusted, 4),
                "distance_km": round(distance, 2),
                "travel_time_hours": round(travel_time, 3),
                "minutes_since_last_transaction": round(max(0.5, 60 / max(tx1h, 1)), 2),
                "transactions_10min": tx10,
                "transactions_1h": tx1h,
                "amount_ratio": round(amount_ratio, 4),
                "merchant_risk": round(merchant_risk, 4),
                "failed_attempts": failed_attempts,
                "pin_attempts": pin_attempts,
                "account_age_days": account_age_by_user[user],
                "session_risk": round(session_risk, 4),
                "ip_risk": round(ip_risk, 4),
                "otp_status": otp_status,
                "biometric_status": biometric_status,
                "is_fraud": is_fraud,
                "scenario": scenario,
                "data_source": "business_rule_augmentation",
            }
        )

    enhanced = pd.DataFrame(records)
    combined = pd.concat([original, enhanced], ignore_index=True, sort=False)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"], utc=True)
    combined = combined.sort_values("timestamp", ignore_index=True)
    combined["timestamp"] = combined["timestamp"].astype(str)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_csv(output_path, index=False)
    return combined


def load_and_merge_external_datasets(
    original_data: pd.DataFrame,
    external_dir: Path | str | None = None,
    max_per_source_fraud: int = 5000,
    max_per_source_nonfraud: int = 20000,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict]:
    """Load pre-mapped external datasets and merge with the original synthetic data."""
    rng = np.random.default_rng(seed)
    external_dir = Path(external_dir) if external_dir else None
    manifest: dict = {"sources": [], "external_rows": 0}

    external_frames: list[pd.DataFrame] = []
    if external_dir and external_dir.exists():
        for csv_file in sorted(external_dir.glob("*_mapped.csv")):
            try:
                ext = pd.read_csv(csv_file, low_memory=False)
                if "is_fraud" not in ext.columns:
                    continue
                source_name = csv_file.stem.replace("_mapped", "")
                fraud = ext[ext["is_fraud"] == 1]
                nonfraud = ext[ext["is_fraud"] == 0]

                sampled_fraud = fraud.sample(min(len(fraud), max_per_source_fraud), random_state=seed) if len(fraud) > max_per_source_fraud else fraud
                sampled_nonfraud = nonfraud.sample(min(len(nonfraud), max_per_source_nonfraud), random_state=seed) if len(nonfraud) > max_per_source_nonfraud else nonfraud

                sampled = pd.concat([sampled_fraud, sampled_nonfraud]).sample(frac=1, random_state=seed).reset_index(drop=True)
                external_frames.append(sampled)
                manifest["sources"].append({
                    "name": source_name, "rows": len(sampled),
                    "fraud_rows": int(sampled["is_fraud"].sum()),
                    "nonfraud_rows": int((sampled["is_fraud"] == 0).sum()),
                    "fraud_rate": float(sampled["is_fraud"].mean()),
                })
            except Exception as exc:
                print(f"Warning: could not load {csv_file.name}: {exc}")

    if external_frames:
        all_external = pd.concat(external_frames, ignore_index=True, sort=False)
        manifest["external_rows"] = len(all_external)
        combined = pd.concat([original_data, all_external], ignore_index=True, sort=False)
    else:
        combined = original_data

    combined["timestamp"] = pd.to_datetime(combined["timestamp"], utc=True, errors="coerce")
    combined = combined.sort_values("timestamp", ignore_index=True)
    combined["timestamp"] = combined["timestamp"].astype(str)
    return combined, manifest
