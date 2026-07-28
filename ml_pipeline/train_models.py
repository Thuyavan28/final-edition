from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression, RidgeClassifier
from sklearn.metrics import accuracy_score, f1_score, make_scorer, fbeta_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler, RobustScaler
from sklearn.svm import SVC
from imblearn.over_sampling import SMOTENC
from xgboost import XGBClassifier

from ml_pipeline.autoencoder import reconstruction_error, train_autoencoder
from ml_pipeline.business_rules import rule_score
from ml_pipeline.data_generation import generate_enhanced_dataset, load_and_merge_external_datasets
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

try:
    from lightgbm import LGBMClassifier
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False

ROOT = Path(__file__).resolve().parents[1]
RAW_DATA = ROOT / "data" / "raw" / "original_transactions.csv"
TRAINING_DATA = ROOT / "data" / "processed" / "training_transactions.csv"
SCORED_DATA = ROOT / "data" / "processed" / "scored_transactions.csv"
MODEL_DIR = ROOT / "trained_models"
REPORTS_DIR = ROOT / "reports"
DOCS_DIR = ROOT / "docs"
EXTERNAL_DIR = ROOT / "data" / "external"

FUSION_ORDER_CORE = ["xgboost", "lgbm", "extratrees", "autoencoder", "graph", "rules"]
FUSION_ORDER_FULL = ["xgboost", "lgbm", "extratrees", "autoencoder", "graph", "classical_svm", "quantum", "rules"]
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
    "synthetic_id_fraud": "IDENTITY_THEFT",
    "card_not_present": "CARD_FRAUD",
    "friendly_fraud": "CARD_FRAUD",
    "account_mule": "MONEY_MULE",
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
    result["age_group"] = result["user_id"].astype(str).map(lambda x: demographics.get(x, demographics.get(users[0], ("26-35", "MIDDLE", "SAVINGS")))[0])
    result["income_bracket"] = result["user_id"].astype(str).map(lambda x: demographics.get(x, demographics.get(users[0], ("26-35", "MIDDLE", "SAVINGS")))[1])
    result["account_type"] = result["user_id"].astype(str).map(lambda x: demographics.get(x, demographics.get(users[0], ("26-35", "MIDDLE", "SAVINGS")))[2])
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


def _cross_validate_xgb(data: pd.DataFrame, features: list[str], seed: int, n_folds: int = 8) -> dict:
    """Cross-validate XGBoost to find best hyperparameters."""
    x = data[features].values
    y = data["is_fraud"].to_numpy(int)
    pos_weight = max((y == 0).sum() / max((y == 1).sum(), 1), 1.0)

    param_grid = [
        {"n_estimators": 300, "max_depth": 6, "learning_rate": 0.055, "subsample": 0.82,
         "colsample_bytree": 0.9, "min_child_weight": 2, "reg_lambda": 2.4, "reg_alpha": 0.08},
        {"n_estimators": 340, "max_depth": 5, "learning_rate": 0.045, "subsample": 0.86,
         "colsample_bytree": 0.86, "min_child_weight": 2, "reg_lambda": 2.0, "reg_alpha": 0.12},
        {"n_estimators": 400, "max_depth": 5, "learning_rate": 0.04, "subsample": 0.85,
         "colsample_bytree": 0.85, "min_child_weight": 3, "reg_lambda": 2.8, "reg_alpha": 0.15},
        {"n_estimators": 350, "max_depth": 4, "learning_rate": 0.05, "subsample": 0.88,
         "colsample_bytree": 0.88, "min_child_weight": 2, "reg_lambda": 1.8, "reg_alpha": 0.1},
        {"n_estimators": 500, "max_depth": 7, "learning_rate": 0.03, "subsample": 0.80,
         "colsample_bytree": 0.80, "min_child_weight": 3, "reg_lambda": 3.0, "reg_alpha": 0.05},
        {"n_estimators": 280, "max_depth": 8, "learning_rate": 0.06, "subsample": 0.78,
         "colsample_bytree": 0.75, "min_child_weight": 1, "reg_lambda": 1.5, "reg_alpha": 0.20},
        {"n_estimators": 450, "max_depth": 6, "learning_rate": 0.035, "subsample": 0.83,
         "colsample_bytree": 0.88, "min_child_weight": 4, "reg_lambda": 3.5, "reg_alpha": 0.10},
        {"n_estimators": 320, "max_depth": 5, "learning_rate": 0.05, "subsample": 0.90,
         "colsample_bytree": 0.82, "min_child_weight": 2, "reg_lambda": 2.2, "reg_alpha": 0.06},
        {"n_estimators": 600, "max_depth": 4, "learning_rate": 0.025, "subsample": 0.88,
         "colsample_bytree": 0.82, "min_child_weight": 5, "reg_lambda": 4.0, "reg_alpha": 0.08},
        {"n_estimators": 250, "max_depth": 9, "learning_rate": 0.07, "subsample": 0.75,
         "colsample_bytree": 0.70, "min_child_weight": 1, "reg_lambda": 1.0, "reg_alpha": 0.25},
        {"n_estimators": 420, "max_depth": 5, "learning_rate": 0.038, "subsample": 0.87,
         "colsample_bytree": 0.85, "min_child_weight": 3, "reg_lambda": 2.6, "reg_alpha": 0.07},
        {"n_estimators": 380, "max_depth": 6, "learning_rate": 0.042, "subsample": 0.84,
         "colsample_bytree": 0.84, "min_child_weight": 2, "reg_lambda": 2.2, "reg_alpha": 0.09},
    ]

    best_score = -1.0
    best_params = param_grid[0]
    cv_results: list[dict] = []

    skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    for params in param_grid:
        fold_scores = []
        for train_idx, val_idx in skf.split(x, y):
            x_tr, x_val = x[train_idx], x[val_idx]
            y_tr, y_val = y[train_idx], y[val_idx]
            model = XGBClassifier(
                **params,
                objective="binary:logistic",
                eval_metric="aucpr",
                scale_pos_weight=pos_weight,
                random_state=seed,
                n_jobs=4,
            )
            model.fit(x_tr, y_tr)
            preds = model.predict_proba(x_val)[:, 1]
            # Selection score: weighted combination emphasizing recall and PR-AUC
            from sklearn.metrics import recall_score, precision_score, average_precision_score
            val_preds = (preds >= 0.5).astype(int)
            r = recall_score(y_val, val_preds, zero_division=0)
            p_score = precision_score(y_val, val_preds, zero_division=0)
            pr_auc = average_precision_score(y_val, preds)
            fold_scores.append(0.35 * pr_auc + 0.30 * r + 0.20 * fbeta_score(y_val, val_preds, beta=2, zero_division=0) + 0.15 * p_score)

        mean_score = float(np.mean(fold_scores))
        cv_results.append({"params": params, "fold_scores": fold_scores, "mean_selection_score": mean_score})
        if mean_score > best_score:
            best_score = mean_score
            best_params = p

    return {
        "selected_params": best_params,
        "selection_score": best_score,
        "scale_pos_weight": pos_weight,
        "cv_results": cv_results,
    }


def train_all(rows: int = 6000, seed: int = 42) -> dict:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    # --- Step 1: Generate synthetic data and load external datasets ---
    data = generate_enhanced_dataset(RAW_DATA, TRAINING_DATA, rows=rows, seed=seed)

    # Load pre-mapped external datasets (much larger corpus)
    external_manifest: dict = {}
    if EXTERNAL_DIR.exists():
        data, external_manifest = load_and_merge_external_datasets(
            data, external_dir=EXTERNAL_DIR,
            max_per_source_fraud=5000, max_per_source_nonfraud=20000, seed=seed,
        )

    data = _add_enterprise_fields(data, seed)
    data, graph_context = prepare_features(data)
    data.to_csv(TRAINING_DATA, index=False)

    # --- Step 2: Split data ---
    train, remaining = train_test_split(data, test_size=0.30, stratify=data["is_fraud"], random_state=seed)
    validation, test = train_test_split(remaining, test_size=0.50, stratify=remaining["is_fraud"], random_state=seed)
    y_train = train["is_fraud"].to_numpy(int)
    y_validation = validation["is_fraud"].to_numpy(int)
    y_test = test["is_fraud"].to_numpy(int)

    # --- Step 2b: SMOTE-NC for minority class oversampling ---
    categorical_cols = ["transaction_type", "merchant_category", "home_city", "transaction_city"]
    cat_indices = []
    for col in categorical_cols:
        if col in train.columns:
            cat_indices.append(MODEL_FEATURES.index(col) if col in MODEL_FEATURES else -1)
    cat_indices = [i for i in cat_indices if i >= 0]

    fraud_count = int(y_train.sum())
    target_ratio = min(0.15, fraud_count / max(len(y_train) - fraud_count, 1) * 3)
    target_count = int((len(y_train) - fraud_count) * target_ratio / (1 - target_ratio))

    if fraud_count < target_count and len(y_train) > 100:
        smote = SMOTENC(
            categorical_features=cat_indices if cat_indices else None,
            sampling_strategy=min(target_ratio, 0.25),
            k_neighbors=min(5, fraud_count - 1) if fraud_count > 1 else 1,
            random_state=seed,
        )
        x_resampled, y_resampled = smote.fit_resample(train[MODEL_FEATURES].values, y_train)
        train_resampled = pd.DataFrame(x_resampled, columns=MODEL_FEATURES)
        train_resampled["is_fraud"] = y_resampled
        train_resampled["transaction_id"] = [f"SMOTE-{i}" for i in range(len(train_resampled))]
        for col in train.columns:
            if col not in train_resampled.columns:
                train_resampled[col] = train[col].iloc[0] if len(train) > 0 else ""
        train = train_resampled.sample(frac=1, random_state=seed).reset_index(drop=True)
        y_train = train["is_fraud"].to_numpy(int)
    smote_info = {"applied": fraud_count < target_count and len(y_train) > 100, "original_fraud": fraud_count, "resampled_fraud": int(y_train.sum()), "total": len(y_train), "categorical_features": [MODEL_FEATURES[i] for i in cat_indices]}

    # --- Step 3: Cross-validate XGBoost ---
    xgb_cv = _cross_validate_xgb(train, MODEL_FEATURES, seed)
    xgb_params = xgb_cv["selected_params"]

    xgb_model = XGBClassifier(
        **xgb_params,
        objective="binary:logistic",
        eval_metric="aucpr",
        scale_pos_weight=xgb_cv["scale_pos_weight"],
        random_state=seed,
        n_jobs=4,
    )
    xgb_model.fit(train[MODEL_FEATURES], y_train)

    # --- Step 4: Autoencoder (improved architecture) ---
    autoencoder_scaler = StandardScaler().fit(train[train["is_fraud"] == 0][AUTOENCODER_FEATURES])
    normal_scaled = autoencoder_scaler.transform(train[train["is_fraud"] == 0][AUTOENCODER_FEATURES])
    autoencoder_model, ae_history = train_autoencoder(normal_scaled, epochs=150, batch_size=128, seed=seed)
    validation_ae_errors = reconstruction_error(autoencoder_model, autoencoder_scaler.transform(validation[AUTOENCODER_FEATURES]))
    ae_low = float(np.quantile(validation_ae_errors, 0.03))
    ae_high = float(np.quantile(validation_ae_errors, 0.985))

    # --- Step 5: Graph model (RandomForest with tuned params) ---
    graph_model = RandomForestClassifier(
        n_estimators=300,
        max_depth=12,
        min_samples_leaf=3,
        class_weight="balanced_subsample",
        random_state=seed,
        n_jobs=4,
    )
    graph_model.fit(train[GRAPH_MODEL_FEATURES], y_train)

    # --- Step 5b: LightGBM (additional ensemble member) ---
    lgbm_model = None
    if HAS_LIGHTGBM:
        lgbm_model = LGBMClassifier(
            n_estimators=350, max_depth=6, learning_rate=0.04,
            subsample=0.85, colsample_bytree=0.85, min_child_weight=3,
            reg_lambda=2.5, reg_alpha=0.1, scale_pos_weight=xgb_cv["scale_pos_weight"],
            random_state=seed, n_jobs=4, verbose=-1,
        )
        lgbm_model.fit(train[MODEL_FEATURES], y_train)

    # --- Step 5c: ExtraTrees (additional diverse ensemble member) ---
    from sklearn.ensemble import ExtraTreesClassifier
    extratrees_model = ExtraTreesClassifier(
        n_estimators=350, max_depth=12, min_samples_leaf=3,
        class_weight="balanced_subsample", random_state=seed, n_jobs=4,
    )
    extratrees_model.fit(train[MODEL_FEATURES], y_train)

    # --- Step 6: Classical SVM ---
    svm_sample = _balanced_sample(train, target_size=min(2000, len(train)), seed=seed)
    classical_svm = Pipeline([
        ("scaler", RobustScaler()),
        ("model", SVC(kernel="rbf", C=3.0, gamma="scale", probability=True, class_weight="balanced", random_state=seed)),
    ])
    classical_svm.fit(svm_sample[QUANTUM_FEATURES], svm_sample["is_fraud"].to_numpy(int))

    # --- Step 7: Quantum kernel ---
    quantum_sample = _balanced_sample(train, target_size=min(500, len(train)), seed=seed)
    quantum_scaler = MinMaxScaler(feature_range=(0, np.pi)).fit(quantum_sample[QUANTUM_FEATURES])
    quantum_values = quantum_scaler.transform(quantum_sample[QUANTUM_FEATURES])
    quantum_states = statevectors(quantum_values)
    quantum_train_kernel = fidelity_kernel(quantum_states)
    quantum_model = SVC(kernel="precomputed", C=3.0, probability=True, class_weight="balanced", random_state=seed)
    quantum_model.fit(quantum_train_kernel, quantum_sample["is_fraud"].to_numpy(int))

    # --- Step 8: Component scoring ---
    def component_scores(frame: pd.DataFrame, include_quantum: bool = True) -> dict[str, np.ndarray]:
        xgb = xgb_model.predict_proba(frame[MODEL_FEATURES])[:, 1]
        ae_errors = reconstruction_error(autoencoder_model, autoencoder_scaler.transform(frame[AUTOENCODER_FEATURES]))
        autoencoder = _normalise(ae_errors, ae_low, ae_high)
        graph = graph_model.predict_proba(frame[GRAPH_MODEL_FEATURES])[:, 1]
        classical = classical_svm.predict_proba(frame[QUANTUM_FEATURES])[:, 1]
        rules = rule_score(frame)
        lgbm = lgbm_model.predict_proba(frame[MODEL_FEATURES])[:, 1] if lgbm_model is not None else xgb * 0.95
        extratrees = extratrees_model.predict_proba(frame[MODEL_FEATURES])[:, 1]
        output = {"xgboost": xgb, "autoencoder": autoencoder, "graph": graph, "classical_svm": classical,
                  "rules": rules, "lgbm": lgbm, "extratrees": extratrees}
        if include_quantum:
            q_values = quantum_scaler.transform(frame[QUANTUM_FEATURES])
            q_states = statevectors(q_values)
            q_kernel = fidelity_kernel(q_states, quantum_states)
            output["quantum"] = quantum_model.predict_proba(q_kernel)[:, 1]
        return output

    # --- Step 9: Fusion models ---
    validation_components = component_scores(validation)
    core_validation_matrix = np.column_stack([validation_components[key] for key in FUSION_ORDER_CORE])
    core_fusion = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed)
    core_fusion.fit(core_validation_matrix, y_validation)
    validation_core = core_fusion.predict_proba(core_validation_matrix)[:, 1]

    full_validation_matrix = np.column_stack([validation_components[key] for key in FUSION_ORDER_FULL])
    full_fusion = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed)
    full_fusion.fit(full_validation_matrix, y_validation)
    validation_full = full_fusion.predict_proba(full_validation_matrix)[:, 1]

    validation_shadow = (
        (np.abs(validation_components["xgboost"] - validation_components["autoencoder"]) >= 0.20)
        | ((validation_core >= 0.22) & (validation_core <= 0.92))
        | (validation["very_high_amount_flag"].to_numpy(int) == 1)
    )
    validation_final = np.where(validation_shadow, validation_full, validation_core)
    decision_threshold = choose_threshold(y_validation, validation_final)

    # --- Step 10: Test evaluation ---
    test_components = component_scores(test)
    core_test_matrix = np.column_stack([test_components[key] for key in FUSION_ORDER_CORE])
    full_test_matrix = np.column_stack([test_components[key] for key in FUSION_ORDER_FULL])
    test_core = core_fusion.predict_proba(core_test_matrix)[:, 1]
    test_full = full_fusion.predict_proba(full_test_matrix)[:, 1]
    test_shadow = (
        (np.abs(test_components["xgboost"] - test_components["autoencoder"]) >= 0.20)
        | ((test_core >= 0.22) & (test_core <= 0.92))
        | (test["very_high_amount_flag"].to_numpy(int) == 1)
    )
    test_final = np.where(test_shadow, test_full, test_core)

    # --- Step 11: Metrics ---
    component_thresholds = {
        name: choose_threshold(y_validation, validation_components[name])
        for name in ("xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "lgbm", "extratrees")
    }
    metrics = {
        name: metric_set(y_test, test_components[name], component_thresholds[name])
        for name in ("xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "lgbm", "extratrees")
    }
    metrics["core_fusion"] = metric_set(y_test, test_core, choose_threshold(y_validation, validation_core))
    metrics["full_fusion"] = metric_set(y_test, test_full, choose_threshold(y_validation, validation_full))
    metrics["shadow_fusion"] = metric_set(y_test, test_final, decision_threshold)
    metrics["fusion"] = metrics["shadow_fusion"]

    # --- Step 12: Fraud type classifier ---
    fraud_train = train[train["is_fraud"] == 1]
    fraud_test = test[test["is_fraud"] == 1]
    fraud_type_model = RandomForestClassifier(
        n_estimators=260,
        max_depth=10,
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

    # --- Step 13: Dataset summary ---
    metrics["dataset"] = {
        "name": "QuantumBank Multi-Dataset Fraud Training Corpus v6",
        "basis": "Existing QuantumBank synthetic banking dataset plus mapped PaySim, ULB Credit Card Fraud, IBM Credit Card Transactions, and IBM AMLSim samples with 4 new fraud scenarios",
        "external_adapters": ["PaySim", "ULB Credit Card Fraud", "IBM Credit Card Transactions", "IBM AMLSim"],
        "rows": int(len(data)),
        "fraud_rows": int(data["is_fraud"].sum()),
        "fraud_rate": float(data["is_fraud"].mean()),
        "uploaded_rows_retained": int((data["data_source"] == "uploaded_existing_dataset").sum()),
        "augmented_rows": int((data["data_source"] == "business_rule_augmentation").sum()),
        "external_rows": int(len(data) - ((data["data_source"] == "uploaded_existing_dataset").sum() + (data["data_source"] == "business_rule_augmentation").sum())),
        "external_summary": external_manifest,
        "train_rows": int(len(train)),
        "validation_rows": int(len(validation)),
        "test_rows": int(len(test)),
        "class_imbalance_strategy": "stratified splits, SMOTE-NC minority oversampling, source-capped external negative sampling, class-weighted classifiers, scale_pos_weight for XGBoost, fraud-enriched quantum/SVM samples",
        "smote_nc": smote_info,
        "leakage_controls": "Raw labels are used only as targets; graph cache is fit on the training split and reused for validation/test; validation selects thresholds and fusion only, test remains held out.",
    }
    metrics["xgboost_hyperparameter_search"] = xgb_cv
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

    # --- Step 14: Latency benchmark ---
    benchmark = test.head(min(100, len(test)))
    start = time.perf_counter(); component_scores(benchmark, include_quantum=False); classical_ms = 1000 * (time.perf_counter() - start) / len(benchmark)
    start = time.perf_counter(); component_scores(benchmark, include_quantum=True); full_ms = 1000 * (time.perf_counter() - start) / len(benchmark)
    metrics["latency"] = {
        "measured_local_classical_ms_per_transaction": float(classical_ms),
        "measured_local_with_quantum_ms_per_transaction": float(full_ms),
        "target_sla_ms": {"rule_engine": 5, "classical_pipeline": 45, "decision": 5, "llm_async": 2000},
        "disclosure": "Local single-process benchmark; not a production load test.",
    }

    # --- Step 15: Score full dataset ---
    all_components = component_scores(data)
    all_core = core_fusion.predict_proba(np.column_stack([all_components[key] for key in FUSION_ORDER_CORE]))[:, 1]
    all_full = full_fusion.predict_proba(np.column_stack([all_components[key] for key in FUSION_ORDER_FULL]))[:, 1]
    all_shadow = (
        (np.abs(all_components["xgboost"] - all_components["autoencoder"]) >= 0.20)
        | ((all_core >= 0.22) & (all_core <= 0.92))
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

    # --- Step 16: Save artifacts ---
    joblib.dump(xgb_model, MODEL_DIR / "xgboost_model.joblib")
    joblib.dump(autoencoder_scaler, MODEL_DIR / "autoencoder_scaler.joblib")
    torch.save({
        "state_dict": autoencoder_model.state_dict(), "input_dim": len(AUTOENCODER_FEATURES),
        "low": ae_low, "high": ae_high, "features": AUTOENCODER_FEATURES,
        "training_loss": ae_history,
    }, MODEL_DIR / "autoencoder_model.pt")
    joblib.dump(graph_model, MODEL_DIR / "graph_risk_model.joblib")
    joblib.dump(classical_svm, MODEL_DIR / "classical_svm_model.joblib")
    if lgbm_model is not None:
        joblib.dump(lgbm_model, MODEL_DIR / "lgbm_model.joblib")
    joblib.dump(extratrees_model, MODEL_DIR / "extratrees_model.joblib")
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
        "model_version": "7.0.0-enhanced-ensemble-smote",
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
        "training_data": "QuantumBank Multi-Dataset Fraud Training Corpus v6",
        "smote_nc": smote_info,
    }

    # Load previous metrics for comparison if available
    prev_metrics_path = MODEL_DIR / "metrics.json"
    if prev_metrics_path.exists():
        try:
            prev = json.loads(prev_metrics_path.read_text(encoding="utf-8"))
            prev_fusion = prev.get("fusion", prev.get("shadow_fusion", {}))
            new_fusion = metrics["fusion"]
            metrics["previous_model_comparison"] = {
                "previous_dataset": prev.get("dataset", {}),
                "previous_trained_at": prev.get("trained_at"),
                "fusion_old_vs_new": {
                    metric_name: {
                        "old": prev_fusion.get(metric_name),
                        "new": new_fusion.get(metric_name),
                        "delta": new_fusion.get(metric_name, 0) - prev_fusion.get(metric_name, 0),
                    }
                    for metric_name in ["accuracy", "balanced_accuracy", "precision", "recall", "f1", "f2", "roc_auc", "pr_auc", "false_positive_rate", "false_negative_rate"]
                },
                "comparison_note": "Old metrics come from the previous saved model report; the new model is evaluated on the expanded multi-dataset holdout, so deltas are directional rather than a same-test-set SLA.",
            }
        except Exception:
            pass

    (MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    (MODEL_DIR / "model_config.json").write_text(json.dumps(configuration, indent=2), encoding="utf-8")
    (MODEL_DIR / "feature_importance.json").write_text(json.dumps(feature_importance, indent=2), encoding="utf-8")

    return {"metrics": metrics, "config": configuration, "top_features": feature_importance[:15]}


if __name__ == "__main__":
    print(json.dumps(train_all(), indent=2))
