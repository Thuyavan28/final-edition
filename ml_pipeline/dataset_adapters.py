"""Adapters for external fraud datasets.

Maps PaySim, ULB Credit Card Fraud, IBM Credit Card Transactions, and
IBM AMLSim into the unified QuantumBank schema. Each adapter produces
a DataFrame with the standard column set used by the training pipeline.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def _safe_str(value: object, prefix: str = "UNK") -> str:
    s = str(value).strip()
    return s if s and s != "nan" else f"{prefix}-MISSING"


def _infer_hour_from_step(step: pd.Series) -> pd.Series:
    return (pd.to_numeric(step, errors="coerce").fillna(0) % 24).astype(int)


def _rolling_avg_spend(amount: pd.Series, window: int = 50) -> pd.Series:
    return np.maximum(amount.rolling(window, min_periods=1).median().fillna(2500), 500)


# ---------------------------------------------------------------------------
# PaySim
# ---------------------------------------------------------------------------
def load_paysim(path: str | Path, max_fraud: int = 2000, max_nonfraud: int = 8000, seed: int = 42) -> pd.DataFrame:
    source = pd.read_csv(path, low_memory=False)
    required = {"step", "type", "amount", "nameOrig", "nameDest", "isFraud"}
    missing = sorted(required - set(source.columns))
    if missing:
        raise ValueError(f"PaySim file is missing columns: {', '.join(missing)}")

    rng = np.random.default_rng(seed)
    step = pd.to_numeric(source["step"], errors="coerce").fillna(0)
    amount = pd.to_numeric(source["amount"], errors="coerce").fillna(0).clip(lower=0)
    old_balance = pd.to_numeric(source.get("oldbalanceOrg", 0), errors="coerce").fillna(0)
    avg_spend = np.maximum(old_balance * 0.10, np.maximum(amount / 2, 500))

    source["_hour"] = _infer_hour_from_step(step)
    source["_is_fraud"] = source["isFraud"].astype(int)

    fraud_mask = source["_is_fraud"] == 1
    nonfraud_mask = ~fraud_mask
    fraud_idx = source.loc[fraud_mask].index
    nonfraud_idx = source.loc[nonfraud_mask].index

    if len(fraud_idx) > max_fraud:
        fraud_idx = rng.choice(fraud_idx, max_fraud, replace=False)
    if len(nonfraud_idx) > max_nonfraud:
        nonfraud_idx = rng.choice(nonfraud_idx, max_nonfraud, replace=False)

    selected = source.loc[np.concatenate([fraud_idx, nonfraud_idx])].copy()
    idx = selected.index
    selected = selected.reset_index(drop=True)

    is_flagged = pd.to_numeric(selected.get("isFlaggedFraud", 0), errors="coerce").fillna(0).astype(int)
    amount_ratio = amount.iloc[idx].values / np.maximum(avg_spend.iloc[idx].values, 1.0)
    amount_ratio = np.clip(amount_ratio, 0, 200)

    frame = pd.DataFrame({
        "transaction_id": [f"PAYSIM-{i}" for i in range(len(selected))],
        "user_id": selected["nameOrig"].astype(str).values,
        "device_id": [_safe_str(v, "DEV") for v in selected["nameOrig"].values],
        "merchant_id": [_safe_str(v, "MER") for v in selected["nameDest"].values],
        "timestamp": (pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(step.iloc[idx].values, unit="h")).astype(str),
        "transaction_type": selected["type"].astype(str).values,
        "merchant_category": selected["type"].astype(str).values,
        "amount": amount.iloc[idx].values,
        "avg_daily_spend": np.round(avg_spend.iloc[idx].values, 2),
        "hour": selected["_hour"].values,
        "new_device": 0,
        "device_trust_score": np.where(is_flagged.values == 1, 0.3, 0.85),
        "distance_km": 0.0,
        "travel_time_hours": 24.0,
        "transactions_10min": 1,
        "transactions_1h": 2,
        "merchant_risk": np.where(is_flagged.values == 1, 0.9, 0.2),
        "failed_attempts": 0,
        "pin_attempts": 1,
        "account_age_days": 365,
        "session_risk": np.where(is_flagged.values == 1, 0.6, 0.1),
        "ip_risk": np.where(is_flagged.values == 1, 0.5, 0.1),
        "home_city": "UNKNOWN",
        "transaction_city": "UNKNOWN",
        "is_fraud": selected["_is_fraud"].values,
        "fraud_type": "NOT_FRAUD",
        "scenario": "paysim_external",
        "data_source": "PaySim external adapter",
        "minutes_since_last_transaction": 1440.0,
    })
    fraud_f = frame["is_fraud"] == 1
    frame.loc[fraud_f, "fraud_type"] = rng.choice(
        ["UPI_FRAUD", "CARD_FRAUD", "ACCOUNT_TAKEOVER", "MONEY_MULE"],
        fraud_f.sum(), p=[0.4, 0.3, 0.2, 0.1],
    )
    return frame


# ---------------------------------------------------------------------------
# ULB Credit Card Fraud (Kaggle)
# ---------------------------------------------------------------------------
def load_kaggle_credit_card(path: str | Path, max_fraud: int = 2000, max_nonfraud: int = 10000, seed: int = 42) -> pd.DataFrame:
    source = pd.read_csv(path, low_memory=False)
    required = {"Time", "Amount", "Class"}
    missing = sorted(required - set(source.columns))
    if missing:
        raise ValueError(f"Kaggle Credit Card file is missing columns: {', '.join(missing)}")

    rng = np.random.default_rng(seed)
    time_seconds = pd.to_numeric(source["Time"], errors="coerce").fillna(0)
    amount = pd.to_numeric(source["Amount"], errors="coerce").fillna(0).clip(lower=0)
    source["_is_fraud"] = source["Class"].astype(int)

    fraud_mask = source["_is_fraud"] == 1
    nonfraud_mask = ~fraud_mask
    fraud_idx = source.loc[fraud_mask].index
    nonfraud_idx = source.loc[nonfraud_mask].index

    if len(fraud_idx) > max_fraud:
        fraud_idx = rng.choice(fraud_idx, max_fraud, replace=False)
    if len(nonfraud_idx) > max_nonfraud:
        nonfraud_idx = rng.choice(nonfraud_idx, max_nonfraud, replace=False)

    selected = source.loc[np.concatenate([fraud_idx, nonfraud_idx])].reset_index(drop=True)
    sel_time = time_seconds.iloc[np.concatenate([fraud_idx, nonfraud_idx])].values
    sel_amount = amount.iloc[np.concatenate([fraud_idx, nonfraud_idx])].values

    user_ids = [f"ANON-{i % 5000}" for i in range(len(selected))]
    device_ids = [f"ANON-DEV-{i % 4000}" for i in range(len(selected))]

    avg_spend = _rolling_avg_spend(pd.Series(sel_amount), window=50).values
    amount_ratio = sel_amount / np.maximum(avg_spend, 1.0)
    amount_ratio = np.clip(amount_ratio, 0, 200)
    hours = ((sel_time // 3600) % 24).astype(int)

    frame = pd.DataFrame({
        "transaction_id": [f"KAGGLE-{i}" for i in range(len(selected))],
        "user_id": user_ids,
        "device_id": device_ids,
        "merchant_id": [f"ANON-MER-{i % 2500}" for i in range(len(selected))],
        "timestamp": (pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(sel_time, unit="s")).astype(str),
        "transaction_type": "CARD",
        "merchant_category": "ANONYMISED",
        "amount": sel_amount,
        "avg_daily_spend": np.round(avg_spend, 2),
        "hour": hours,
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
        "is_fraud": selected["_is_fraud"].values,
        "fraud_type": "CARD_FRAUD",
        "scenario": "kaggle_credit_card_external",
        "data_source": "Kaggle Credit Card Fraud external adapter",
        "minutes_since_last_transaction": np.round(np.maximum(1, 60 / np.maximum(2, 1)), 2),
    })
    fraud_f = frame["is_fraud"] == 1
    frame.loc[fraud_f, "fraud_type"] = rng.choice(
        ["CARD_FRAUD", "ACCOUNT_TAKEOVER", "IDENTITY_THEFT", "UPI_FRAUD"],
        fraud_f.sum(), p=[0.5, 0.25, 0.15, 0.1],
    )
    # Preserve PCA features from ULB dataset
    pca_cols = [name for name in source.columns if name.startswith("V")]
    if pca_cols:
        pca_data = source[pca_cols].iloc[np.concatenate([fraud_idx, nonfraud_idx])].reset_index(drop=True)
        for col in pca_cols:
            frame[f"kaggle_{col.lower()}"] = pd.to_numeric(pca_data[col], errors="coerce").fillna(0).values
    return frame


# ---------------------------------------------------------------------------
# IBM Credit Card Transactions
# ---------------------------------------------------------------------------
def load_ibm_credit_card(
    tx_path: str | Path,
    users_path: str | Path | None = None,
    cards_path: str | Path | None = None,
    max_fraud: int = 10000,
    max_nonfraud: int = 40000,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    source = pd.read_csv(tx_path, low_memory=False, dtype=str)

    source["is_fraud_int"] = source["Is Fraud?"].map(lambda x: 1 if str(x).strip() == "Yes" else 0)
    amount = pd.to_numeric(source["Amount"].str.replace("$", "", regex=False), errors="coerce").fillna(0).clip(lower=0)
    hour = pd.to_numeric(source["Time"].str.split(":").str[0], errors="coerce").fillna(12).astype(int)
    source["_amount"] = amount
    source["_hour"] = hour

    # User info for account_age_days estimation
    user_ages: dict[str, int] = {}
    if users_path and Path(users_path).exists():
        users_df = pd.read_csv(users_path, dtype=str)
        for _, row in users_df.iterrows():
            user_ages[str(row.get("Person", ""))] = int(float(row.get("Current Age", 65)))

    fraud_mask = source["is_fraud_int"] == 1
    nonfraud_mask = ~fraud_mask
    fraud_idx = source.loc[fraud_mask].index
    nonfraud_idx = source.loc[nonfraud_mask].index

    if len(fraud_idx) > max_fraud:
        fraud_idx = rng.choice(fraud_idx, max_fraud, replace=False)
    if len(nonfraud_idx) > max_nonfraud:
        nonfraud_idx = rng.choice(nonfraud_idx, max_nonfraud, replace=False)

    selected_idx = np.concatenate([fraud_idx, nonfraud_idx])
    selected = source.loc[selected_idx].reset_index(drop=True)
    sel_amount = selected["_amount"].values
    sel_hour = selected["_hour"].values

    user_col = selected["User"].astype(str).values
    merchant_city = selected["Merchant City"].astype(str).fillna("UNKNOWN").values
    use_chip = selected["Use Chip"].astype(str).values
    mcc = pd.to_numeric(selected["MCC"], errors="coerce").fillna(0).values

    avg_spend = _rolling_avg_spend(pd.Series(sel_amount), window=50).values
    amount_ratio = sel_amount / np.maximum(avg_spend, 1.0)
    amount_ratio = np.clip(amount_ratio, 0, 200)

    chip_risk = np.where(np.isin(use_chip, ["Online", " Chip Transaction"]), 0.25, 0.15)
    online_flag = (use_chip == "Online").astype(float)

    frame = pd.DataFrame({
        "transaction_id": [f"IBM-CC-{i}" for i in range(len(selected))],
        "user_id": ["USER-" + u.replace(" ", "-") for u in user_col],
        "device_id": ["DEV-" + u.replace(" ", "-") for u in user_col],
        "merchant_id": ["MER-" + mc.replace(" ", "-") for mc in merchant_city],
        "timestamp": (pd.Timestamp("2026-01-01", tz="UTC") + pd.to_timedelta(
            (selected["Year"].fillna("2026").astype(int) - 2026) * 8760 * 3600
            + selected["Month"].fillna(1).astype(int) * 30 * 86400
            + sel_hour * 3600
            , unit="s"
        )).astype(str),
        "transaction_type": np.where(online_flag == 1, "Online", "Card"),
        "merchant_category": np.where(mcc > 0, "MCC-" + mcc.astype(int).astype(str), "UNKNOWN"),
        "amount": np.round(sel_amount, 2),
        "avg_daily_spend": np.round(avg_spend, 2),
        "hour": sel_hour,
        "new_device": 0,
        "device_trust_score": np.round(0.85 - 0.2 * online_flag, 4),
        "distance_km": 0.0,
        "travel_time_hours": 24.0,
        "transactions_10min": 1,
        "transactions_1h": 2,
        "merchant_risk": np.round(chip_risk, 4),
        "failed_attempts": 0,
        "pin_attempts": 1,
        "account_age_days": 365,
        "session_risk": np.round(0.1 + 0.3 * online_flag, 4),
        "ip_risk": np.round(0.1 + 0.25 * online_flag, 4),
        "home_city": "UNKNOWN",
        "transaction_city": merchant_city,
        "is_fraud": selected["is_fraud_int"].values,
        "fraud_type": "CARD_FRAUD",
        "scenario": "ibm_credit_card_external",
        "data_source": "IBM Credit Card Transactions external adapter",
        "minutes_since_last_transaction": np.round(np.maximum(1, 60 / np.maximum(2, 1)), 2),
    })
    fraud_f = frame["is_fraud"] == 1
    frame.loc[fraud_f, "fraud_type"] = rng.choice(
        ["CARD_FRAUD", "ACCOUNT_TAKEOVER", "IDENTITY_THEFT", "MONEY_MULE", "MERCHANT_FRAUD"],
        fraud_f.sum(), p=[0.40, 0.25, 0.15, 0.10, 0.10],
    )
    return frame


# ---------------------------------------------------------------------------
# IBM AMLSim
# ---------------------------------------------------------------------------
def load_ibm_amlsim(
    tx_path: str | Path,
    accounts_path: str | Path | None = None,
    alerts_path: str | Path | None = None,
    max_fraud: int = 5000,
    max_nonfraud: int = 20000,
    seed: int = 42,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    source = pd.read_csv(tx_path, low_memory=False)

    required = {"TX_ID", "SENDER_ACCOUNT_ID", "RECEIVER_ACCOUNT_ID", "TX_AMOUNT", "IS_FRAUD"}
    missing = sorted(required - set(source.columns))
    if missing:
        raise ValueError(f"AMLSim file is missing columns: {', '.join(missing)}")

    amount = pd.to_numeric(source["TX_AMOUNT"], errors="coerce").fillna(0).clip(lower=0)
    is_fraud = source["IS_FRAUD"].astype(int)
    source["_amount"] = amount
    source["_is_fraud"] = is_fraud

    fraud_mask = is_fraud == 1
    nonfraud_mask = ~fraud_mask
    fraud_idx = source.loc[fraud_mask].index
    nonfraud_idx = source.loc[nonfraud_mask].index

    if len(fraud_idx) > max_fraud:
        fraud_idx = rng.choice(fraud_idx, max_fraud, replace=False)
    if len(nonfraud_idx) > max_nonfraud:
        nonfraud_idx = rng.choice(nonfraud_idx, max_nonfraud, replace=False)

    selected_idx = np.concatenate([fraud_idx, nonfraud_idx])
    selected = source.loc[selected_idx].reset_index(drop=True)
    sel_amount = selected["_amount"].values

    tx_type = selected.get("TX_TYPE", pd.Series("TRANSFER")).fillna("TRANSFER").astype(str).values
    ts = pd.to_datetime(selected.get("TIMESTAMP", pd.Series("2026-01-01")), errors="coerce")
    ts = ts.fillna(pd.Timestamp("2026-01-01", tz="UTC"))
    hour = ts.dt.hour.fillna(12).astype(int).values

    avg_spend = _rolling_avg_spend(pd.Series(sel_amount), window=50).values
    amount_ratio = sel_amount / np.maximum(avg_spend, 1.0)
    amount_ratio = np.clip(amount_ratio, 0, 200)

    sender = selected["SENDER_ACCOUNT_ID"].astype(str).values
    receiver = selected["RECEIVER_ACCOUNT_ID"].astype(str).values

    frame = pd.DataFrame({
        "transaction_id": ["AMLSIM-" + str(i) for i in selected["TX_ID"].values],
        "user_id": ["AML-SENDER-" + s for s in sender],
        "device_id": ["AML-DEVICE-" + s for s in sender],
        "merchant_id": ["AML-RECEIVER-" + r for r in receiver],
        "timestamp": ts.astype(str).values,
        "transaction_type": np.where(np.isin(tx_type, ["CASH_IN", "CASH_OUT"]), "CASH", "TRANSFER"),
        "merchant_category": tx_type,
        "amount": np.round(sel_amount, 2),
        "avg_daily_spend": np.round(avg_spend, 2),
        "hour": hour,
        "new_device": 0,
        "device_trust_score": 0.75,
        "distance_km": 0.0,
        "travel_time_hours": 24.0,
        "transactions_10min": 1,
        "transactions_1h": 2,
        "merchant_risk": 0.3,
        "failed_attempts": 0,
        "pin_attempts": 1,
        "account_age_days": 365,
        "session_risk": 0.15,
        "ip_risk": 0.15,
        "home_city": "US",
        "transaction_city": "US",
        "is_fraud": selected["_is_fraud"].values,
        "fraud_type": "MONEY_MULE",
        "scenario": "ibm_amlsim_external",
        "data_source": "IBM AMLSim external adapter",
        "minutes_since_last_transaction": np.round(np.maximum(1, 60 / np.maximum(2, 1)), 2),
    })
    fraud_f = frame["is_fraud"] == 1
    frame.loc[fraud_f, "fraud_type"] = rng.choice(
        ["MONEY_MULE", "ACCOUNT_TAKEOVER", "CARD_FRAUD", "MERCHANT_FRAUD"],
        fraud_f.sum(), p=[0.50, 0.25, 0.15, 0.10],
    )
    return frame


# ---------------------------------------------------------------------------
# Combined loader
# ---------------------------------------------------------------------------
def load_all_external(
    output_dir: str | Path,
    seed: int = 42,
    paysim_max_fraud: int = 2000,
    paysim_max_nonfraud: int = 8000,
    ulb_max_fraud: int = 2000,
    ulb_max_nonfraud: int = 10000,
    ibm_card_max_fraud: int = 10000,
    ibm_card_max_nonfraud: int = 40000,
    amlsim_max_fraud: int = 5000,
    amlsim_max_nonfraud: int = 20000,
    download: bool = False,
    refresh: bool = True,
    chunk_size: int = 500000,
) -> tuple[pd.DataFrame, dict]:
    import kagglehub

    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    combined_path = out / "combined_external_training.csv"
    manifest_path = out / "combined_external_manifest.json"

    rng = np.random.default_rng(seed)

    if not refresh and combined_path.exists():
        combined = pd.read_csv(combined_path, low_memory=False)
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        return combined, manifest

    manifest: dict = {
        "config": {
            "seed": seed,
            "output_dir": str(out),
            "refresh": refresh,
            "download": download,
            "chunk_size": chunk_size,
            "paysim_max_fraud": paysim_max_fraud,
            "paysim_max_nonfraud": paysim_max_nonfraud,
            "ulb_max_fraud": ulb_max_fraud,
            "ulb_max_nonfraud": ulb_max_nonfraud,
            "ibm_card_max_fraud": ibm_card_max_fraud,
            "ibm_card_max_nonfraud": ibm_card_max_nonfraud,
            "amlsim_max_fraud": amlsim_max_fraud,
            "amlsim_max_nonfraud": amlsim_max_nonfraud,
        },
        "sources": [],
    }
    file_map: dict[str, str] = {}

    # ---- PaySim ----
    paysim_path = kagglehub.dataset_download("ealaxi/paysim1", quiet=True)
    paysim_csv = list(Path(paysim_path).glob("*.csv"))[0]
    file_map["paysim:" + paysim_csv.name] = str(paysim_csv)
    paysim_frame = load_paysim(paysim_csv, max_fraud=paysim_max_fraud, max_nonfraud=paysim_max_nonfraud, seed=seed)
    paysim_frame.to_csv(out / "paysim_mapped.csv", index=False)
    manifest["sources"].append({
        "name": "PaySim", "rows": len(paysim_frame),
        "fraud_rows": int(paysim_frame["is_fraud"].sum()),
        "nonfraud_rows": int((paysim_frame["is_fraud"] == 0).sum()),
        "fraud_rate": float(paysim_frame["is_fraud"].mean()),
    })

    # ---- ULB Credit Card ----
    ulb_path = kagglehub.dataset_download("mlg-ulb/creditcardfraud", quiet=True)
    ulb_csv = list(Path(ulb_path).glob("*.csv"))[0]
    file_map["ulb_creditcard:" + ulb_csv.name] = str(ulb_csv)
    ulb_frame = load_kaggle_credit_card(ulb_csv, max_fraud=ulb_max_fraud, max_nonfraud=ulb_max_nonfraud, seed=seed)
    ulb_frame.to_csv(out / "ulb_creditcard_mapped.csv", index=False)
    manifest["sources"].append({
        "name": "ULB Credit Card Fraud", "rows": len(ulb_frame),
        "fraud_rows": int(ulb_frame["is_fraud"].sum()),
        "nonfraud_rows": int((ulb_frame["is_fraud"] == 0).sum()),
        "fraud_rate": float(ulb_frame["is_fraud"].mean()),
    })

    # ---- IBM Credit Card ----
    ibm_base = kagglehub.dataset_download("ealtman2019/credit-card-transactions", quiet=True)
    ibm_files = {f.name: f for f in Path(ibm_base).glob("*")}
    ibm_tx = ibm_files.get("credit_card_transactions-ibm_v2.csv")
    ibm_users = ibm_files.get("sd254_users.csv")
    ibm_cards = ibm_files.get("sd254_cards.csv")
    if ibm_tx:
        for k, v in ibm_files.items():
            file_map["ibm_credit_card:" + k] = str(v)
        ibm_frame = load_ibm_credit_card(
            ibm_tx, users_path=str(ibm_users) if ibm_users else None,
            cards_path=str(ibm_cards) if ibm_cards else None,
            max_fraud=ibm_card_max_fraud, max_nonfraud=ibm_card_max_nonfraud, seed=seed,
        )
        ibm_frame.to_csv(out / "ibm_credit_card_mapped.csv", index=False)
        manifest["sources"].append({
            "name": "IBM Credit Card Transactions", "rows": len(ibm_frame),
            "fraud_rows": int(ibm_frame["is_fraud"].sum()),
            "nonfraud_rows": int((ibm_frame["is_fraud"] == 0).sum()),
            "fraud_rate": float(ibm_frame["is_fraud"].mean()),
        })

    # ---- IBM AMLSim ----
    amlsim_base = kagglehub.dataset_download("anshankul/ibm-amlsim-example-dataset", quiet=True)
    amlsim_files = {f.name: f for f in Path(amlsim_base).glob("*")}
    amlsim_tx = amlsim_files.get("transactions.csv")
    amlsim_accts = amlsim_files.get("accounts.csv")
    amlsim_alerts = amlsim_files.get("alerts.csv")
    if amlsim_tx:
        for k, v in amlsim_files.items():
            file_map["ibm_amlsim:" + k] = str(v)
        amlsim_frame = load_ibm_amlsim(
            amlsim_tx,
            accounts_path=str(amlsim_accts) if amlsim_accts else None,
            alerts_path=str(amlsim_alerts) if amlsim_alerts else None,
            max_fraud=amlsim_max_fraud, max_nonfraud=amlsim_max_nonfraud, seed=seed,
        )
        amlsim_frame.to_csv(out / "ibm_amlsim_mapped.csv", index=False)
        manifest["sources"].append({
            "name": "IBM AMLSim", "rows": len(amlsim_frame),
            "fraud_rows": int(amlsim_frame["is_fraud"].sum()),
            "nonfraud_rows": int((amlsim_frame["is_fraud"] == 0).sum()),
            "fraud_rate": float(amlsim_frame["is_fraud"].mean()),
        })

    # ---- Combine ----
    frames = [f for f in [paysim_frame, ulb_frame, ibm_frame, amlsim_frame] if f is not None]
    combined = pd.concat(frames, ignore_index=True, sort=False)
    combined["timestamp"] = pd.to_datetime(combined["timestamp"], utc=True, errors="coerce")
    combined = combined.sort_values("timestamp", ignore_index=True)
    combined["timestamp"] = combined["timestamp"].astype(str)

    combined.to_csv(combined_path, index=False)
    manifest["files"] = file_map
    manifest["rows"] = len(combined)
    manifest["fraud_rows"] = int(combined["is_fraud"].sum())
    manifest["fraud_rate"] = float(combined["is_fraud"].mean())
    manifest["sampling_strategy"] = (
        "all eligible fraud up to source caps plus deterministic legitimate samples; "
        "raw labels are not used as model features"
    )
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return combined, manifest


def main() -> None:
    import json

    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", choices=["paysim", "kaggle", "ibm_card", "amlsim", "all"])
    parser.add_argument("input", nargs="?", help="Input file (ignored for 'all')")
    parser.add_argument("output", nargs="?", help="Output file (ignored for 'all')")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    if args.dataset == "all":
        output_dir = Path(args.output or "data/external")
        _, manifest = load_all_external(output_dir, seed=args.seed, refresh=args.refresh)
        print(json.dumps(manifest, indent=2))
    elif args.dataset == "paysim":
        frame = load_paysim(args.input, seed=args.seed)
    elif args.dataset == "kaggle":
        frame = load_kaggle_credit_card(args.input, seed=args.seed)
    elif args.dataset == "ibm_card":
        frame = load_ibm_credit_card(args.input, seed=args.seed)
    elif args.dataset == "amlsim":
        frame = load_ibm_amlsim(args.input, seed=args.seed)
    if args.dataset != "all":
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(args.output, index=False)
        print(f"Wrote {len(frame):,} mapped rows to {args.output}")
