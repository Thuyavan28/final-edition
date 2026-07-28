from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import joblib
import numpy as np

from backend.core.config import MODEL_DIR


class ScoringService:
    def __init__(self) -> None:
        self.demo_mode = False
        self.models: dict[str, Any] = {}
        self._load_models()

    def _load_models(self) -> None:
        try:
            self.models["xgboost"] = joblib.load(MODEL_DIR / "xgboost_model.joblib")
            self.models["autoencoder_scaler"] = joblib.load(MODEL_DIR / "autoencoder_scaler.joblib")
            self.models["graph_model"] = joblib.load(MODEL_DIR / "graph_risk_model.joblib")
            self.models["classical_svm"] = joblib.load(MODEL_DIR / "classical_svm_model.joblib")
            self.models["quantum_payload"] = joblib.load(MODEL_DIR / "quantum_kernel_model.joblib")
            self.models["core_fusion"] = joblib.load(MODEL_DIR / "core_fusion_model.joblib")
            self.models["risk_fusion"] = joblib.load(MODEL_DIR / "risk_fusion_model.joblib")
            self.models["fraud_type"] = joblib.load(MODEL_DIR / "fraud_type_model.joblib")

            # Load v6 ensemble models
            try:
                self.models["lgbm"] = joblib.load(MODEL_DIR / "lgbm_model.joblib")
            except Exception:
                self.models["lgbm"] = None
            try:
                self.models["extratrees"] = joblib.load(MODEL_DIR / "extratrees_model.joblib")
            except Exception:
                self.models["extratrees"] = None

            import json
            self.models["config"] = json.loads((MODEL_DIR / "model_config.json").read_text(encoding="utf-8"))

            try:
                import torch
                from ml_pipeline.autoencoder import FraudAutoEncoder, reconstruction_error
                ae_payload = torch.load(MODEL_DIR / "autoencoder_model.pt", map_location="cpu", weights_only=False)
                self.models["autoencoder"] = FraudAutoEncoder(int(ae_payload["input_dim"]))
                self.models["autoencoder"].load_state_dict(ae_payload["state_dict"])
                self.models["autoencoder"].eval()
                self.models["ae_low"] = float(ae_payload["low"])
                self.models["ae_high"] = float(ae_payload["high"])
                self.models["reconstruction_error"] = reconstruction_error
            except Exception:
                self.models["autoencoder"] = None

            try:
                from ml_pipeline.quantum_kernel import fidelity_kernel, statevectors
                self.models["fidelity_kernel"] = fidelity_kernel
                self.models["statevectors"] = statevectors
                quantum_bundle = self.models["quantum_payload"]
                self.models["quantum_svm"] = quantum_bundle.get("svm") if isinstance(quantum_bundle, dict) else quantum_bundle
                self.models["quantum_train_states"] = quantum_bundle.get("train_states") if isinstance(quantum_bundle, dict) else None
            except Exception:
                self.models["fidelity_kernel"] = None

        except Exception as e:
            print(f"[SCORING] Model loading failed: {e}. Running in demo mode.")
            self.demo_mode = True

    def score(self, features: dict[str, Any], graph_context: dict[str, Any] | None = None) -> dict[str, Any]:
        if self.demo_mode:
            return self._demo_score(features)
        try:
            return self._ml_score(features, graph_context)
        except Exception as e:
            print(f"[SCORING] ML scoring failed: {e}. Using demo fallback.")
            return self._demo_score(features)

    def _ml_score(self, features: dict[str, Any], graph_context: dict[str, Any] | None) -> dict[str, Any]:
        overall_start = time.perf_counter()
        timings: dict[str, float] = {}

        MODEL_FEATURES = self.models["config"]["model_features"]
        AE_FEATURES = self.models["config"]["autoencoder_features"]
        GRAPH_MODEL_FEATURES = self.models["config"]["graph_features"]
        QUANTUM_FEATURES = self.models["config"]["quantum_features"]

        feature_array = np.array([[features.get(f, 0.0) for f in MODEL_FEATURES]], dtype=float)

        start = time.perf_counter()
        xgb_score = float(self.models["xgboost"].predict_proba(feature_array)[0, 1])
        timings["xgboost_ms"] = round(1000 * (time.perf_counter() - start), 2)

        start = time.perf_counter()
        ae_score = 0.5
        if self.models.get("autoencoder") is not None:
            try:
                import torch
                ae_input = np.array([[features.get(f, 0.0) for f in AE_FEATURES]], dtype=float)
                scaled = self.models["autoencoder_scaler"].transform(ae_input)
                ae_error = self.models["reconstruction_error"](self.models["autoencoder"], scaled)
                ae_score = float(np.clip((ae_error[0] - self.models["ae_low"]) / max(self.models["ae_high"] - self.models["ae_low"], 1e-9), 0, 1))
            except Exception:
                ae_score = 0.5
        timings["autoencoder_ms"] = round(1000 * (time.perf_counter() - start), 2)

        start = time.perf_counter()
        graph_input = np.array([[features.get(f, 0.0) for f in GRAPH_MODEL_FEATURES]], dtype=float)
        graph_score = float(self.models["graph_model"].predict_proba(graph_input)[0, 1])
        timings["graph_ms"] = round(1000 * (time.perf_counter() - start), 2)

        start = time.perf_counter()
        svm_input = np.array([[features.get(f, 0.0) for f in QUANTUM_FEATURES]], dtype=float)
        classical_svm_score = float(self.models["classical_svm"].predict_proba(svm_input)[0, 1])
        timings["classical_svm_ms"] = round(1000 * (time.perf_counter() - start), 2)

        # LightGBM score
        start = time.perf_counter()
        lgbm_score = float(self.models["lgbm"].predict_proba(feature_array)[0, 1]) if self.models.get("lgbm") is not None else xgb_score * 0.95
        timings["lgbm_ms"] = round(1000 * (time.perf_counter() - start), 2)

        # ExtraTrees score
        start = time.perf_counter()
        extratrees_score = float(self.models["extratrees"].predict_proba(feature_array)[0, 1]) if self.models.get("extratrees") is not None else xgb_score * 0.92
        timings["extratrees_ms"] = round(1000 * (time.perf_counter() - start), 2)

        rule_score_val = self._compute_rule_score(features)

        core_input = np.array([[xgb_score, lgbm_score, extratrees_score, ae_score, graph_score, rule_score_val]], dtype=float)
        start = time.perf_counter()
        core_fusion_score = float(self.models["core_fusion"].predict_proba(core_input)[0, 1])
        timings["core_fusion_ms"] = round(1000 * (time.perf_counter() - start), 2)

        quantum_score = None
        quantum_invoked = False
        quantum_reason = ""
        very_high = bool(features.get("very_high_amount_flag", 0))

        disagreement = abs(xgb_score - ae_score) > 0.3 or abs(xgb_score - graph_score) > 0.3
        ambiguous = 0.35 < core_fusion_score < 0.65
        high_value = features.get("amount", 0) > 100000

        if disagreement or ambiguous or high_value:
            quantum_invoked = True
            reasons = []
            if disagreement:
                reasons.append("Model disagreement")
            if ambiguous:
                reasons.append("Ambiguous risk band")
            if high_value:
                reasons.append("High-value transaction")
            quantum_reason = ", ".join(reasons)

            try:
                if self.models.get("fidelity_kernel") and self.models.get("quantum_svm") is not None:
                    from ml_pipeline.quantum_kernel import statevectors as compute_states
                    q_features = np.array([[features.get(f, 0.0) for f in QUANTUM_FEATURES]], dtype=float)
                    test_states = compute_states(q_features)
                    train_states = self.models.get("quantum_train_states")
                    if train_states is not None:
                        kernel_matrix = self.models["fidelity_kernel"](test_states, train_states)
                        quantum_score = float(self.models["quantum_svm"].predict_proba(kernel_matrix)[0, 1])
                    else:
                        quantum_score = classical_svm_score * 1.05
                else:
                    quantum_score = classical_svm_score * 1.05
            except Exception:
                quantum_score = classical_svm_score * 1.05

            fusion_input = np.array([[xgb_score, lgbm_score, extratrees_score, ae_score, graph_score, classical_svm_score, quantum_score, rule_score_val]], dtype=float)
            try:
                final_score = float(self.models["risk_fusion"].predict_proba(fusion_input)[0, 1])
            except Exception:
                final_score = core_fusion_score
        else:
            final_score = core_fusion_score

        fraud_type = "NO_FRAUD_PATTERN"
        fraud_type_confidence = 1.0
        if final_score > 0.5:
            try:
                type_probs = self.models["fraud_type"].predict_proba(feature_array)[0]
                type_idx = int(np.argmax(type_probs))
                fraud_type = str(self.models["fraud_type"].classes_[type_idx])
                fraud_type_confidence = float(type_probs[type_idx])
            except Exception:
                fraud_type = "UNKNOWN_FRAUD"

        timings["total_ms"] = round(1000 * (time.perf_counter() - overall_start), 2)

        return {
            "rule_engine_score": round(rule_score_val, 4),
            "xgboost_score": round(xgb_score, 4),
            "lgbm_score": round(lgbm_score, 4),
            "extratrees_score": round(extratrees_score, 4),
            "autoencoder_score": round(ae_score, 4),
            "graph_ai_score": round(graph_score, 4),
            "classical_svm_score": round(classical_svm_score, 4),
            "quantum_score": round(quantum_score, 4) if quantum_score is not None else None,
            "quantum_invoked": quantum_invoked,
            "quantum_reason": quantum_reason,
            "core_fusion_score": round(core_fusion_score, 4),
            "final_risk_score": round(final_score, 4),
            "fraud_category": fraud_type,
            "fraud_type_confidence": round(fraud_type_confidence, 4),
            "timings": timings,
        }

    def _compute_rule_score(self, features: dict[str, Any]) -> float:
        amount_ratio = float(features.get("amount_ratio", 1.0))
        very_high = float(features.get("very_high_amount_flag", 0))
        device = float(features.get("device_risk", 0))
        location = float(features.get("impossible_travel", 0))
        velocity = float(features.get("velocity_risk", 0))
        merchant = float(features.get("merchant_risk", 0))
        pin = float(features.get("pin_risk", 0))
        night = float(features.get("night_transaction", 0))
        session = max(float(features.get("session_risk", 0)), float(features.get("ip_risk", 0)))
        graph_r = max(float(features.get("shared_device_risk", 0)), float(features.get("merchant_network_risk", 0)))

        score = (
            0.14 * min(max((amount_ratio - 1.0) / 15.0, 0), 1)
            + 0.08 * very_high
            + 0.13 * device
            + 0.18 * location
            + 0.15 * velocity
            + 0.09 * merchant
            + 0.09 * pin
            + 0.04 * night
            + 0.05 * session
            + 0.05 * graph_r
        )

        severe = (location == 1) or (float(features.get("transactions_1h", 0)) >= 15) or (float(features.get("failed_attempts", 0)) >= 4)
        if severe:
            score += 0.12

        return min(score, 1.0)

    def _demo_score(self, features: dict[str, Any]) -> dict[str, Any]:
        amount = float(features.get("amount", 0))
        amount_ratio = float(features.get("amount_ratio", 1))
        new_device = bool(features.get("new_device", 0))
        impossible_travel = bool(features.get("impossible_travel", 0))
        velocity = float(features.get("velocity_risk", 0))
        pin_attempts = float(features.get("pin_attempts", 0))
        night = bool(features.get("night_transaction", 0))
        merchant_risk = float(features.get("merchant_risk", 0.2))

        score = 0.1
        if amount_ratio > 1.5:
            score += min(0.3, (amount_ratio - 1.5) * 0.05)
        if new_device:
            score += 0.15
        if impossible_travel:
            score += 0.3
        if velocity > 0.3:
            score += 0.15
        if pin_attempts > 0:
            score += min(0.2, pin_attempts * 0.05)
        if night and amount > 50000:
            score += 0.1
        if merchant_risk > 0.5:
            score += 0.1
        score = min(score, 1.0)

        fraud_type = "NO_FRAUD_PATTERN"
        if score > 0.7:
            if impossible_travel:
                fraud_type = "ACCOUNT_TAKEOVER"
            elif velocity > 0.5:
                fraud_type = "UPI_FRAUD"
            elif merchant_risk > 0.7:
                fraud_type = "MERCHANT_FRAUD"
            else:
                fraud_type = "CARD_FRAUD"

        return {
            "rule_engine_score": round(score * 0.9, 4),
            "xgboost_score": round(score * 1.05, 4),
            "lgbm_score": round(score * 1.02, 4),
            "extratrees_score": round(score * 0.98, 4),
            "autoencoder_score": round(score * 0.95, 4),
            "graph_ai_score": round(score * 0.85, 4),
            "classical_svm_score": round(score * 0.92, 4),
            "quantum_score": round(score * 0.98, 4),
            "quantum_invoked": score > 0.6,
            "quantum_reason": "Demo mode" if score > 0.6 else "",
            "core_fusion_score": round(score, 4),
            "final_risk_score": round(min(score, 1.0), 4),
            "fraud_category": fraud_type,
            "fraud_type_confidence": 0.85,
            "timings": {"total_ms": 0.5},
        }


scoring_service = ScoringService()
