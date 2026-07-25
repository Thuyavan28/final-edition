from __future__ import annotations

from typing import Any


class InvestigationService:
    @staticmethod
    def generate(payload: dict[str, Any], model_result: dict[str, Any], assessment: dict[str, Any]) -> dict[str, Any]:
        components = model_result["components"]
        evidence = assessment["evidence"]
        evidence_lines = [item["message"] for item in evidence] or ["No material deviation from the behavioural baseline was detected."]
        quantum_text = (
            f"Quantum shadow validation {components['quantum']:.1%}."
            if model_result["shadow_invoked"] and components.get("quantum") is not None
            else "Quantum shadow validation was skipped because the classical models agreed outside the ambiguity band."
        )
        narrative = (
            f"Transaction {payload.get('transaction_id', 'LIVE')} received a final fraud risk of {model_result['fusion_score']:.1%}. "
            f"The likely category is {assessment['fraud_type'].replace('_', ' ').title()} with {assessment['fraud_type_confidence']:.1%} confidence. "
            f"The adaptive policy selected {assessment['decision'].replace('_', ' ').lower()}. "
            + " ".join(evidence_lines[:5])
        )
        return {
            "engine": "asynchronous_explainable_investigation_generator",
            "summary": narrative,
            "fraud_category": assessment["fraud_type"],
            "model_analysis": (
                f"XGBoost {components['xgboost']:.1%}; AutoEncoder {components['autoencoder']:.1%}; "
                f"graph risk {components['graph']:.1%}; classical RBF-SVM {components['classical_svm']:.1%}; "
                f"rule risk {components['rules']:.1%}. {quantum_text}"
            ),
            "evidence": evidence_lines,
            "timeline": [
                {"stage": "Transaction received", "status": "COMPLETE"},
                {"stage": "Rules and features evaluated", "status": "COMPLETE"},
                {"stage": "Classical AI ensemble scored", "status": "COMPLETE"},
                {"stage": "Quantum shadow validation", "status": "COMPLETE" if model_result["shadow_invoked"] else "SKIPPED"},
                {"stage": "Adaptive security action selected", "status": "COMPLETE"},
            ],
            "recommended_actions": [key.replace("_", " ").title() for key, enabled in assessment["actions"].items() if enabled],
            "analyst_note": "The LLM/report layer explains evidence but never authorises or blocks a payment. Connect a governed provider only for language refinement.",
        }
