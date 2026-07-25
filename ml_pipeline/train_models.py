from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.svm import SVC
from xgboost import XGBClassifier

from ml_pipeline.autoencoder import reconstruction_error, train_autoencoder
from ml_pipeline.business_rules import rule_score
from ml_pipeline.data_generation import generate_enhanced_dataset
from ml_pipeline.evaluation import choose_threshold, metric_set
from ml_pipeline.features import (
    AUTOENCODER_FEATURES,
    GRAPH_MODEL_FEATURES,
    MODEL_FEATURES,
    QUANTUM_FEATURES,
    graph_context_to_dict,
    prepare_features,
)
from ml_pipeline.quantum_kernel import fidelity_kernel, statevectors

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = ROOT / "data" / "raw" / "original_transactions.csv"
TRAINING_DATA = ROOT / "data" / "processed" / "training_transactions.csv"
SCORED_DATA = ROOT / "data" / "processed" / "scored_transactions.csv"
MODEL_DIR = ROOT / "trained_models"
REPORTS_DIR = ROOT / "reports"
DOCS_DIR = ROOT / "docs"

FUSION_ORDER_CORE = ["xgboost", "autoencoder", "graph", "rules"]
FUSION_ORDER_FULL = ["xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules"]
POLICY_THRESHOLDS = {"medium": 0.30, "high": 0.75, "critical": 0.90}
FRAUD_TYPE_MAP = {
    "account_takeover": "ACCOUNT_TAKEOVER",
    "impossible_travel": "ACCOUNT_TAKEOVER",
    "velocity_fraud": "UPI_FRAUD",
    "fraud_ring": "MONEY_MULE",
    "merchant_risk": "MERCHANT_FRAUD",
    "night_large": "CARD_FRAUD",
    "high_amount_genuine": "CARD_FRAUD",
    "new_device_genuine": "ACCOUNT_TAKEOVER",
    "original_mvp": "CARD_FRAUD",
}


def _normalise(values: np.ndarray, low: float, high: float) -> np.ndarray:
    return np.clip((values - low) / max(high - low, 1e-9), 0, 1)


def _balanced_sample(frame: pd.DataFrame, target_size: int, seed: int) -> pd.DataFrame:
    fraud = frame[frame["is_fraud"] == 1]
    normal = frame[frame["is_fraud"] == 0]
    half = target_size // 2
    sampled_fraud = fraud.sample(min(len(fraud), half), random_state=seed)
    sampled_normal = normal.sample(min(len(normal), target_size - len(sampled_fraud)), random_state=seed)
    return pd.concat([sampled_fraud, sampled_normal]).sample(frac=1, random_state=seed)


def _add_enterprise_fields(data: pd.DataFrame, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    result = data.copy()
    users = sorted(result["user_id"].astype(str).unique())
    age_options = ["18-25", "26-35", "36-50", "51+"]
    income_options = ["LOW", "MIDDLE", "UPPER_MIDDLE", "HIGH"]
    account_options = ["SAVINGS", "SALARY", "CURRENT"]
    demographics: dict[str, tuple[str, str, str]] = {}
    for user in users:
        stable = sum(ord(char) for char in user)
        demographics[user] = (
            age_options[stable % len(age_options)],
            income_options[(stable // 3) % len(income_options)],
            account_options[(stable // 7) % len(account_options)],
        )
    result["age_group"] = result["user_id"].astype(str).map(lambda x: demographics[x][0])
    result["income_bracket"] = result["user_id"].astype(str).map(lambda x: demographics[x][1])
    result["account_type"] = result["user_id"].astype(str).map(lambda x: demographics[x][2])
    result["cold_start_flag"] = (pd.to_numeric(result["account_age_days"], errors="coerce").fillna(365) < 30).astype(int)

    peer = (
        result[result["cold_start_flag"] == 0]
        .groupby(["age_group", "income_bracket", "account_type"], as_index=False)
        .agg(peer_avg_daily_spend=("avg_daily_spend", "median"), peer_members=("user_id", "nunique"))
    )
    result = result.merge(peer, on=["age_group", "income_bracket", "account_type"], how="left")
    result["peer_avg_daily_spend"] = result["peer_avg_daily_spend"].fillna(result["avg_daily_spend"].median())
    result["peer_members"] = result["peer_members"].fillna(1)
    cold = result["cold_start_flag"] == 1
    result.loc[cold, "avg_daily_spend"] = result.loc[cold, "peer_avg_daily_spend"]
    result["peer_baseline_used"] = cold.astype(int)
    result["baseline_confidence"] = np.where(cold, np.clip(result["peer_members"] / 25, 0.35, 0.85), 1.0)

    result["fraud_type"] = "NOT_FRAUD"
    fraud_mask = result["is_fraud"].astype(int) == 1
    result.loc[fraud_mask, "fraud_type"] = result.loc[fraud_mask, "scenario"].map(FRAUD_TYPE_MAP).fillna("IDENTITY_THEFT")
    # Make original records more diverse without using authentication outcomes as labels.
    original_fraud = fraud_mask & (result["scenario"] == "original_mvp")
    alternatives = np.array(["CARD_FRAUD", "UPI_FRAUD", "ACCOUNT_TAKEOVER", "IDENTITY_THEFT"])
    result.loc[original_fraud, "fraud_type"] = rng.choice(alternatives, original_fraud.sum(), p=[0.40, 0.25, 0.25, 0.10])
    return result


def _distribution_baseline(frame: pd.DataFrame, features: list[str]) -> dict:
    baseline: dict[str, dict] = {}
    for feature in features:
        values = pd.to_numeric(frame[feature], errors="coerce").dropna().to_numpy(float)
        if len(values) == 0:
            continue
        quantiles = np.unique(np.quantile(values, np.linspace(0, 1, 11)))
        if len(quantiles) < 3:
            quantiles = np.array([values.min() - 1e-6, values.mean(), values.max() + 1e-6])
        counts, edges = np.histogram(values, bins=quantiles)
        proportions = (counts / max(counts.sum(), 1)).tolist()
        baseline[feature] = {
            "mean": float(values.mean()),
            "std": float(values.std()),
            "min": float(values.min()),
            "max": float(values.max()),
            "bin_edges": edges.tolist(),
            "bin_proportions": proportions,
        }
    return baseline


def _weights(model: LogisticRegression, names: list[str]) -> dict[str, float]:
    raw = np.abs(model.coef_[0])
    total = float(raw.sum()) or 1.0
    return {name: float(value / total) for name, value in zip(names, raw)}


def train_all(rows: int = 6000, seed: int = 42) -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    data = generate_enhanced_dataset(RAW_DATA, TRAINING_DATA, rows=rows, seed=seed)
    data = _add_enterprise_fields(data, seed)
    data, graph_context = prepare_features(data)
    data.to_csv(TRAINING_DATA, index=False)

    train, remaining = train_test_split(data, test_size=0.30, stratify=data["is_fraud"], random_state=seed)
    validation, test = train_test_split(remaining, test_size=0.50, stratify=remaining["is_fraud"], random_state=seed)
    y_train = train["is_fraud"].to_numpy(int)
    y_validation = validation["is_fraud"].to_numpy(int)
    y_test = test["is_fraud"].to_numpy(int)

    xgb_model = XGBClassifier(
        n_estimators=340,
        max_depth=5,
        learning_rate=0.045,
        subsample=0.86,
        colsample_bytree=0.86,
        min_child_weight=2,
        reg_lambda=2.0,
        reg_alpha=0.12,
        objective="binary:logistic",
        eval_metric="aucpr",
        random_state=seed,
        n_jobs=4,
    )
    xgb_model.fit(train[MODEL_FEATURES], y_train)

    autoencoder_scaler = StandardScaler().fit(train[train["is_fraud"] == 0][AUTOENCODER_FEATURES])
    normal_scaled = autoencoder_scaler.transform(train[train["is_fraud"] == 0][AUTOENCODER_FEATURES])
    autoencoder_model, ae_history = train_autoencoder(normal_scaled, epochs=42, batch_size=128, seed=seed)
    validation_ae_errors = reconstruction_error(autoencoder_model, autoencoder_scaler.transform(validation[AUTOENCODER_FEATURES]))
    ae_low = float(np.quantile(validation_ae_errors, 0.03))
    ae_high = float(np.quantile(validation_ae_errors, 0.985))

    graph_model = RandomForestClassifier(
        n_estimators=260,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=4,
    )
    graph_model.fit(train[GRAPH_MODEL_FEATURES], y_train)

    svm_sample = _balanced_sample(train, target_size=min(1800, len(train)), seed=seed)
    classical_svm = Pipeline([
        ("scaler", MinMaxScaler(feature_range=(0, np.pi))),
        ("model", SVC(kernel="rbf", C=2.5, gamma="scale", probability=True, class_weight="balanced", random_state=seed)),
    ])
    classical_svm.fit(svm_sample[QUANTUM_FEATURES], svm_sample["is_fraud"].to_numpy(int))

    quantum_sample = _balanced_sample(train, target_size=min(420, len(train)), seed=seed)
    quantum_scaler = MinMaxScaler(feature_range=(0, np.pi)).fit(quantum_sample[QUANTUM_FEATURES])
    quantum_values = quantum_scaler.transform(quantum_sample[QUANTUM_FEATURES])
    quantum_states = statevectors(quantum_values)
    quantum_train_kernel = fidelity_kernel(quantum_states)
    quantum_model = SVC(kernel="precomputed", C=2.5, probability=True, class_weight="balanced", random_state=seed)
    quantum_model.fit(quantum_train_kernel, quantum_sample["is_fraud"].to_numpy(int))

    def component_scores(frame: pd.DataFrame, include_quantum: bool = True) -> dict[str, np.ndarray]:
        xgb = xgb_model.predict_proba(frame[MODEL_FEATURES])[:, 1]
        ae_errors = reconstruction_error(autoencoder_model, autoencoder_scaler.transform(frame[AUTOENCODER_FEATURES]))
        autoencoder = _normalise(ae_errors, ae_low, ae_high)
        graph = graph_model.predict_proba(frame[GRAPH_MODEL_FEATURES])[:, 1]
        classical = classical_svm.predict_proba(frame[QUANTUM_FEATURES])[:, 1]
        rules = rule_score(frame)
        output = {"xgboost": xgb, "autoencoder": autoencoder, "graph": graph, "classical_svm": classical, "rules": rules}
        if include_quantum:
            q_values = quantum_scaler.transform(frame[QUANTUM_FEATURES])
            q_states = statevectors(q_values)
            q_kernel = fidelity_kernel(q_states, quantum_states)
            output["quantum"] = quantum_model.predict_proba(q_kernel)[:, 1]
        return output

    validation_components = component_scores(validation)
    core_validation_matrix = np.column_stack([validation_components[key] for key in FUSION_ORDER_CORE])
    core_fusion = LogisticRegression(max_iter=1800, class_weight="balanced", random_state=seed)
    core_fusion.fit(core_validation_matrix, y_validation)
    validation_core = core_fusion.predict_proba(core_validation_matrix)[:, 1]

    full_validation_matrix = np.column_stack([validation_components[key] for key in FUSION_ORDER_FULL])
    full_fusion = LogisticRegression(max_iter=1800, class_weight="balanced", random_state=seed)
    full_fusion.fit(full_validation_matrix, y_validation)
    validation_full = full_fusion.predict_proba(full_validation_matrix)[:, 1]
    validation_shadow = (
        (np.abs(validation_components["xgboost"] - validation_components["autoencoder"]) >= 0.22)
        | ((validation_core >= 0.24) & (validation_core <= 0.91))
        | (validation["very_high_amount_flag"].to_numpy(int) == 1)
    )
    validation_final = np.where(validation_shadow, validation_full, validation_core)
    decision_threshold = choose_threshold(y_validation, validation_final)

    test_components = component_scores(test)
    core_test_matrix = np.column_stack([test_components[key] for key in FUSION_ORDER_CORE])
    full_test_matrix = np.column_stack([test_components[key] for key in FUSION_ORDER_FULL])
    test_core = core_fusion.predict_proba(core_test_matrix)[:, 1]
    test_full = full_fusion.predict_proba(full_test_matrix)[:, 1]
    test_shadow = (
        (np.abs(test_components["xgboost"] - test_components["autoencoder"]) >= 0.22)
        | ((test_core >= 0.24) & (test_core <= 0.91))
        | (test["very_high_amount_flag"].to_numpy(int) == 1)
    )
    test_final = np.where(test_shadow, test_full, test_core)

    component_thresholds = {
        name: choose_threshold(y_validation, validation_components[name])
        for name in ("xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules")
    }
    metrics = {
        name: metric_set(y_test, test_components[name], component_thresholds[name])
        for name in ("xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules")
    }
    metrics["core_fusion"] = metric_set(y_test, test_core, choose_threshold(y_validation, validation_core))
    metrics["full_fusion"] = metric_set(y_test, test_full, choose_threshold(y_validation, validation_full))
    metrics["shadow_fusion"] = metric_set(y_test, test_final, decision_threshold)
    metrics["fusion"] = metrics["shadow_fusion"]

    fraud_train = train[train["is_fraud"] == 1]
    fraud_test = test[test["is_fraud"] == 1]
    fraud_type_model = RandomForestClassifier(
        n_estimators=240,
        max_depth=9,
        min_samples_leaf=2,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=4,
    )
    fraud_type_model.fit(fraud_train[MODEL_FEATURES], fraud_train["fraud_type"])
    fraud_type_prediction = fraud_type_model.predict(fraud_test[MODEL_FEATURES])
    metrics["fraud_type_classifier"] = {
        "accuracy": float(accuracy_score(fraud_test["fraud_type"], fraud_type_prediction)),
        "macro_f1": float(f1_score(fraud_test["fraud_type"], fraud_type_prediction, average="macro", zero_division=0)),
        "classes": list(map(str, fraud_type_model.classes_)),
        "test_rows": int(len(fraud_test)),
    }

    metrics["dataset"] = {
        "name": "QuantumBank Synthetic Banking Dataset v3",
        "basis": "1,600 uploaded MVP records plus controlled scenarios derived from the supplied business rules",
        "external_adapters": ["PaySim", "Kaggle Credit Card Fraud"],
        "rows": int(len(data)),
        "fraud_rows": int(data["is_fraud"].sum()),
        "fraud_rate": float(data["is_fraud"].mean()),
        "uploaded_rows_retained": int((data["data_source"] == "uploaded_existing_dataset").sum()),
        "augmented_rows": int((data["data_source"] == "business_rule_augmentation").sum()),
        "train_rows": int(len(train)),
        "validation_rows": int(len(validation)),
        "test_rows": int(len(test)),
        "class_imbalance_strategy": "stratified splits, class-weighted classifiers, fraud-enriched quantum/SVM samples; no OTP/biometric target leakage",
    }
    metrics["fusion_design"] = {
        "method": "two-stage weighted stacking meta-learner",
        "core_order": FUSION_ORDER_CORE,
        "full_order": FUSION_ORDER_FULL,
        "core_weights": _weights(core_fusion, FUSION_ORDER_CORE),
        "full_weights": _weights(full_fusion, FUSION_ORDER_FULL),
        "shadow_invocation_rate": float(test_shadow.mean()),
        "shadow_trigger": "QSVC runs only for model disagreement, ambiguous core risk, or very-high-value transactions",
    }
    metrics["policy_thresholds"] = POLICY_THRESHOLDS
    metrics["decision_threshold"] = float(decision_threshold)
    metrics["trained_at"] = datetime.now(timezone.utc).isoformat()

    # Local benchmark: informative only, not a production SLA.
    benchmark = test.head(min(100, len(test)))
    start = time.perf_counter(); component_scores(benchmark, include_quantum=False); classical_ms = 1000 * (time.perf_counter() - start) / len(benchmark)
    start = time.perf_counter(); component_scores(benchmark, include_quantum=True); full_ms = 1000 * (time.perf_counter() - start) / len(benchmark)
    metrics["latency"] = {
        "measured_local_classical_ms_per_transaction": float(classical_ms),
        "measured_local_with_quantum_ms_per_transaction": float(full_ms),
        "target_sla_ms": {"rule_engine": 5, "classical_pipeline": 45, "decision": 5, "llm_async": 2000},
        "disclosure": "Local single-process benchmark; not a production load test.",
    }

    all_components = component_scores(data)
    all_core = core_fusion.predict_proba(np.column_stack([all_components[key] for key in FUSION_ORDER_CORE]))[:, 1]
    all_full = full_fusion.predict_proba(np.column_stack([all_components[key] for key in FUSION_ORDER_FULL]))[:, 1]
    all_shadow = (
        (np.abs(all_components["xgboost"] - all_components["autoencoder"]) >= 0.22)
        | ((all_core >= 0.24) & (all_core <= 0.91))
        | (data["very_high_amount_flag"].to_numpy(int) == 1)
    )
    all_final = np.where(all_shadow, all_full, all_core)
    scored = data.copy()
    for key, values in all_components.items():
        scored[f"{key}_score"] = np.round(values, 6)
    scored["core_fusion_score"] = np.round(all_core, 6)
    scored["full_fusion_score"] = np.round(all_full, 6)
    scored["quantum_shadow_invoked"] = all_shadow.astype(int)
    scored["fraud_score"] = np.round(all_final, 6)
    scored["predicted_fraud_type"] = "NOT_FRAUD"
    predicted_high = all_final >= POLICY_THRESHOLDS["high"]
    if predicted_high.any():
        scored.loc[predicted_high, "predicted_fraud_type"] = fraud_type_model.predict(scored.loc[predicted_high, MODEL_FEATURES])
    scored["risk_level"] = np.select(
        [all_final >= POLICY_THRESHOLDS["critical"], all_final >= POLICY_THRESHOLDS["high"], all_final >= POLICY_THRESHOLDS["medium"]],
        ["CRITICAL", "HIGH", "MEDIUM"], default="NORMAL"
    )
    scored["decision"] = np.select(
        [scored["risk_level"] == "CRITICAL", scored["risk_level"] == "HIGH", scored["risk_level"] == "MEDIUM"],
        ["BLOCK_AND_FREEZE", "BIOMETRIC_REQUIRED", "OTP_REQUIRED"], default="APPROVE"
    )
    scored["timestamp"] = scored["timestamp"].astype(str)
    scored.to_csv(SCORED_DATA, index=False)

    joblib.dump(xgb_model, MODEL_DIR / "xgboost_model.joblib")
    joblib.dump(autoencoder_scaler, MODEL_DIR / "autoencoder_scaler.joblib")
    torch.save({
        "state_dict": autoencoder_model.state_dict(), "input_dim": len(AUTOENCODER_FEATURES),
        "low": ae_low, "high": ae_high, "features": AUTOENCODER_FEATURES,
        "training_loss": ae_history,
    }, MODEL_DIR / "autoencoder_model.pt")
    joblib.dump(graph_model, MODEL_DIR / "graph_risk_model.joblib")
    joblib.dump(classical_svm, MODEL_DIR / "classical_svm_model.joblib")
    joblib.dump({
        "scaler": quantum_scaler, "model": quantum_model, "train_states": quantum_states,
        "features": QUANTUM_FEATURES,
        "implementation": "Locally simulated four-qubit statevector fidelity kernel with precomputed-kernel SVC",
    }, MODEL_DIR / "quantum_kernel_model.joblib")
    joblib.dump(core_fusion, MODEL_DIR / "core_fusion_model.joblib")
    joblib.dump(full_fusion, MODEL_DIR / "risk_fusion_model.joblib")
    joblib.dump(fraud_type_model, MODEL_DIR / "fraud_type_model.joblib")
    joblib.dump(graph_context_to_dict(graph_context), MODEL_DIR / "graph_context.joblib")

    peer_profiles = (
        data.groupby(["age_group", "income_bracket", "account_type"], as_index=False)
        .agg(avg_daily_spend=("avg_daily_spend", "median"), members=("user_id", "nunique"), transaction_count=("transaction_id", "count"))
        .to_dict(orient="records")
    )
    (MODEL_DIR / "peer_profiles.json").write_text(json.dumps(peer_profiles, indent=2), encoding="utf-8")
    drift_baseline = _distribution_baseline(train, ["amount_ratio", "distance_log", "transactions_1h", "merchant_risk", "device_risk", "behavioral_risk"])
    (MODEL_DIR / "drift_baseline.json").write_text(json.dumps(drift_baseline, indent=2), encoding="utf-8")

    feature_importance = sorted(
        [{"feature": feature, "importance": float(value)} for feature, value in zip(MODEL_FEATURES, xgb_model.feature_importances_)],
        key=lambda item: item["importance"], reverse=True,
    )
    configuration = {
        "model_version": "3.0.0-winning-edition",
        "model_features": MODEL_FEATURES,
        "autoencoder_features": AUTOENCODER_FEATURES,
        "graph_features": GRAPH_MODEL_FEATURES,
        "quantum_features": QUANTUM_FEATURES,
        "core_fusion_order": FUSION_ORDER_CORE,
        "fusion_order": FUSION_ORDER_FULL,
        "decision_threshold": float(decision_threshold),
        "risk_thresholds": POLICY_THRESHOLDS,
        "shadow_policy": metrics["fusion_design"]["shadow_trigger"],
        "quantum_status": "Shadow validation benchmark on a simulator; no quantum hardware or quantum-advantage claim",
        "graph_status": "Precomputed NetworkX-style structural features cached for constant-time inference; not GraphSAGE/GAT",
        "llm_status": "Asynchronous deterministic report by default; governed provider adapter can refine language only",
        "compliance_status": "Design alignment only; not certified for RBI, PCI DSS, DPDP or GDPR compliance",
    }
    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (MODEL_DIR / "model_config.json").write_text(json.dumps(configuration, indent=2), encoding="utf-8")
    (MODEL_DIR / "feature_importance.json").write_text(json.dumps(feature_importance, indent=2), encoding="utf-8")

    return {"metrics": metrics, "config": configuration, "top_features": feature_importance[:15]}


if __name__ == "__main__":
    print(json.dumps(train_all(), indent=2))
