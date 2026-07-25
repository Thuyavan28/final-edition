from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import torch

from ml_pipeline.autoencoder import FraudAutoEncoder, reconstruction_error
from ml_pipeline.business_rules import rule_score
from ml_pipeline.features import (
    AUTOENCODER_FEATURES,
    GRAPH_MODEL_FEATURES,
    MODEL_FEATURES,
    QUANTUM_FEATURES,
    graph_context_from_dict,
    prepare_features,
)
from ml_pipeline.quantum_kernel import fidelity_kernel, statevectors


def _normalise(value: np.ndarray, low: float, high: float) -> np.ndarray:
    return np.clip((value - low) / max(high - low, 1e-9), 0, 1)


@dataclass
class ModelRegistry:
    model_dir: Path

    def __post_init__(self) -> None:
        required = [
            "xgboost_model.joblib", "autoencoder_scaler.joblib", "autoencoder_model.pt",
            "graph_risk_model.joblib", "classical_svm_model.joblib", "quantum_kernel_model.joblib",
            "core_fusion_model.joblib", "risk_fusion_model.joblib", "fraud_type_model.joblib",
            "graph_context.joblib", "metrics.json", "model_config.json", "peer_profiles.json",
            "drift_baseline.json", "feature_importance.json",
        ]
        missing = [name for name in required if not (self.model_dir / name).exists()]
        if missing:
            raise RuntimeError(f"Missing trained artifacts: {', '.join(missing)}. Run: python -m ml_pipeline.train_models")

        self.xgboost = joblib.load(self.model_dir / "xgboost_model.joblib")
        self.autoencoder_scaler = joblib.load(self.model_dir / "autoencoder_scaler.joblib")
        ae_payload = torch.load(self.model_dir / "autoencoder_model.pt", map_location="cpu", weights_only=False)
        self.autoencoder = FraudAutoEncoder(int(ae_payload["input_dim"]))
        self.autoencoder.load_state_dict(ae_payload["state_dict"])
        self.autoencoder.eval()
        self.autoencoder_low = float(ae_payload["low"])
        self.autoencoder_high = float(ae_payload["high"])
        self.graph_model = joblib.load(self.model_dir / "graph_risk_model.joblib")
        self.classical_svm = joblib.load(self.model_dir / "classical_svm_model.joblib")
        self.quantum_payload = joblib.load(self.model_dir / "quantum_kernel_model.joblib")
        self.core_fusion = joblib.load(self.model_dir / "core_fusion_model.joblib")
        self.fusion_model = joblib.load(self.model_dir / "risk_fusion_model.joblib")
        self.fraud_type_model = joblib.load(self.model_dir / "fraud_type_model.joblib")
        self.graph_context = graph_context_from_dict(joblib.load(self.model_dir / "graph_context.joblib"))
        self.metrics = json.loads((self.model_dir / "metrics.json").read_text(encoding="utf-8"))
        self.config = json.loads((self.model_dir / "model_config.json").read_text(encoding="utf-8"))
        self.feature_importance = json.loads((self.model_dir / "feature_importance.json").read_text(encoding="utf-8"))

    def prepare(self, payload: dict[str, Any]) -> pd.DataFrame:
        row = payload.copy()
        row["transaction_id"] = row.get("transaction_id") or "LIVE"
        row["avg_daily_spend"] = float(row.get("avg_daily_spend") or 2800.0)
        row["amount_ratio"] = float(row["amount"]) / max(float(row["avg_daily_spend"]), 1.0)
        frame, _ = prepare_features(pd.DataFrame([row]), context=self.graph_context)
        return frame

    def score(self, payload: dict[str, Any]) -> dict[str, Any]:
        overall_start = time.perf_counter()
        start = time.perf_counter()
        frame = self.prepare(payload)
        feature_ms = 1000 * (time.perf_counter() - start)

        stage: dict[str, float] = {"feature_engineering_ms": round(feature_ms, 4)}

        start = time.perf_counter()
        xgb = float(self.xgboost.predict_proba(frame[MODEL_FEATURES])[0, 1])
        stage["xgboost_ms"] = round(1000 * (time.perf_counter() - start), 4)

        start = time.perf_counter()
        scaled = self.autoencoder_scaler.transform(frame[AUTOENCODER_FEATURES])
        ae_error = reconstruction_error(self.autoencoder, scaled)
        autoencoder = float(_normalise(ae_error, self.autoencoder_low, self.autoencoder_high)[0])
        stage["autoencoder_ms"] = round(1000 * (time.perf_counter() - start), 4)

        start = time.perf_counter()
        graph = float(self.graph_model.predict_proba(frame[GRAPH_MODEL_FEATURES])[0, 1])
        stage["graph_cache_and_model_ms"] = round(1000 * (time.perf_counter() - start), 4)

        start = time.perf_counter()
        classical = float(self.classical_svm.predict_proba(frame[QUANTUM_FEATURES])[0, 1])
        stage["classical_svm_ms"] = round(1000 * (time.perf_counter() - start), 4)

        start = time.perf_counter()
        rules = float(rule_score(frame)[0])
        stage["rule_engine_ms"] = round(1000 * (time.perf_counter() - start), 4)

        core_map = {"xgboost": xgb, "autoencoder": autoencoder, "graph": graph, "rules": rules}
        core_input = np.array([[core_map[name] for name in self.config["core_fusion_order"]]], dtype=float)
        start = time.perf_counter()
        core_score = float(self.core_fusion.predict_proba(core_input)[0, 1])
        stage["core_fusion_ms"] = round(1000 * (time.perf_counter() - start), 4)

        very_high = bool(int(frame.iloc[0]["very_high_amount_flag"]))
        shadow_invoked = abs(xgb - autoencoder) >= 0.22 or 0.24 <= core_score <= 0.91 or very_high
        quantum: float | None = None
        fusion = core_score
        if shadow_invoked:
            start = time.perf_counter()
            q_scaled = self.quantum_payload["scaler"].transform(frame[QUANTUM_FEATURES])
            q_states = statevectors(q_scaled)
            q_kernel = fidelity_kernel(q_states, self.quantum_payload["train_states"])
            quantum = float(self.quantum_payload["model"].predict_proba(q_kernel)[0, 1])
            stage["quantum_shadow_ms"] = round(1000 * (time.perf_counter() - start), 4)
            full_map = {
                "xgboost": xgb, "autoencoder": autoencoder, "graph": graph,
                "classical_svm": classical, "quantum": quantum, "rules": rules,
            }
            full_input = np.array([[full_map[name] for name in self.config["fusion_order"]]], dtype=float)
            start = time.perf_counter()
            fusion = float(self.fusion_model.predict_proba(full_input)[0, 1])
            stage["shadow_fusion_ms"] = round(1000 * (time.perf_counter() - start), 4)
        else:
            stage["quantum_shadow_ms"] = 0.0
            stage["shadow_fusion_ms"] = 0.0

        start = time.perf_counter()
        type_probabilities = self.fraud_type_model.predict_proba(frame[MODEL_FEATURES])[0]
        type_index = int(np.argmax(type_probabilities))
        fraud_type = str(self.fraud_type_model.classes_[type_index])
        fraud_type_confidence = float(type_probabilities[type_index])
        stage["fraud_type_ms"] = round(1000 * (time.perf_counter() - start), 4)
        stage["model_pipeline_ms"] = round(1000 * (time.perf_counter() - overall_start), 4)

        component_map = {
            "xgboost": xgb,
            "autoencoder": autoencoder,
            "graph": graph,
            "classical_svm": classical,
            "quantum": quantum,
            "rules": rules,
        }
        return {
            "components": {key: (round(value, 6) if value is not None else None) for key, value in component_map.items()},
            "core_fusion_score": round(core_score, 6),
            "fusion_score": round(fusion, 6),
            "shadow_invoked": shadow_invoked,
            "shadow_reason": self._shadow_reason(xgb, autoencoder, core_score, very_high),
            "fraud_type": fraud_type,
            "fraud_type_confidence": round(fraud_type_confidence, 6),
            "enriched_features": frame.iloc[0].to_dict(),
            "timings": stage,
        }

    @staticmethod
    def _shadow_reason(xgb: float, autoencoder: float, core_score: float, very_high: bool) -> str:
        reasons = []
        if abs(xgb - autoencoder) >= 0.22:
            reasons.append("XGBoost and AutoEncoder disagreement")
        if 0.24 <= core_score <= 0.91:
            reasons.append("ambiguous core risk band")
        if very_high:
            reasons.append("very-high-value transaction")
        return ", ".join(reasons) if reasons else "classical models agreed"
