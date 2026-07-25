from __future__ import annotations

import json
import time
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

from backend.app.core.config import DATABASE_PATH, MODEL_DIR, TEST_CASES_PATH
from backend.app.db.database import Database
from backend.app.schemas.transaction import CaseUpdate, FeedbackInput, TransactionInput
from backend.app.services.baseline_service import BaselineService
from backend.app.services.business_rule_engine import BusinessRuleEngine
from backend.app.services.case_management_service import CaseManagementService
from backend.app.services.dashboard_service import DashboardService
from backend.app.services.drift_monitoring_service import DriftMonitoringService
from backend.app.services.device_fingerprint_service import DeviceFingerprintService
from backend.app.services.graph_cache_service import GraphFeatureCache
from backend.app.services.investigation_service import InvestigationService
from backend.app.services.model_registry import ModelRegistry
from backend.app.services.simulation_engine import get_scenarios, run_simulation
from backend.app.services.explainability import ExplainabilityService
from backend.app.services.llm_copilot import LLMCopilotService
from backend.app.services.quantum_visualizer import get_circuit_description, get_feature_space_comparison, get_quantum_state_snapshot
from backend.app.services.telemetry_service import TelemetryService

router = APIRouter(prefix="/api")
registry = ModelRegistry(model_dir=MODEL_DIR)
rules = BusinessRuleEngine(thresholds=registry.config["risk_thresholds"])
baseline_service = BaselineService(MODEL_DIR / "peer_profiles.json")
graph_cache = GraphFeatureCache(MODEL_DIR / "graph_context.joblib")
dashboard_service = DashboardService(metrics=registry.metrics)
investigation_service = InvestigationService()
database = Database(DATABASE_PATH)
case_service = CaseManagementService(database)
drift_service = DriftMonitoringService(MODEL_DIR / "drift_baseline.json")
device_fingerprint_service = DeviceFingerprintService()
telemetry = TelemetryService()
explainability_service = ExplainabilityService(model_dir=MODEL_DIR)
llm_copilot = LLMCopilotService()


@router.get("/dashboard")
def dashboard() -> dict:
    return dashboard_service.dashboard(telemetry.summary(), case_service.feedback_summary())


@router.get("/transactions")
def transactions(limit: int = Query(default=100, ge=1, le=500), risk: str | None = None, search: str | None = None) -> list[dict]:
    return dashboard_service.transactions(limit=limit, risk=risk, search=search)


@router.get("/model/metrics")
def model_metrics() -> dict:
    return registry.metrics


@router.get("/model/architecture")
def model_architecture() -> dict:
    return {
        "version": registry.config["model_version"],
        "business_question": "How do we detect fraud in real time while keeping genuine users unblocked?",
        "components": [
            {"name": "Business Rule Engine", "status": "working", "role": "fast deterministic safeguards and policy overrides", "path": "synchronous"},
            {"name": "XGBoost", "status": "trained", "role": "primary structured-data fraud classifier", "path": "synchronous"},
            {"name": "AutoEncoder", "status": "trained", "role": "unseen-behaviour anomaly detection", "path": "synchronous"},
            {"name": "Graph Intelligence", "status": "trained and cached", "role": "shared-device, merchant-network and fraud-ring signals", "path": "precomputed cache lookup"},
            {"name": "Classical RBF-SVM", "status": "trained benchmark", "role": "same-feature baseline for the quantum comparison", "path": "synchronous"},
            {"name": "Quantum kernel SVM", "status": "trained simulator shadow", "role": "edge-case validation when classical models disagree", "path": "conditional shadow"},
            {"name": "Weighted Stacking", "status": "trained", "role": "learned core and full meta-learners", "path": "synchronous"},
            {"name": "Fraud Category Classifier", "status": "trained", "role": "Account Takeover, UPI, Card, Money Mule, Merchant and Identity Theft classification", "path": "post-score"},
            {"name": "Adaptive Security", "status": "working", "role": "approve, OTP, biometric, customer confirmation, block/freeze", "path": "synchronous"},
            {"name": "Case Management + Feedback", "status": "working", "role": "assignment, notes, TP/FP labels and retraining queue", "path": "operational"},
            {"name": "Investigation Report", "status": "working", "role": "auditable evidence narrative; never makes the decision", "path": "asynchronous-ready"},
        ],
        "fusion": registry.metrics["fusion_design"],
        "policy_thresholds": registry.config["risk_thresholds"],
        "graph_cache": graph_cache.status(),
        "technical_limits": [registry.config["quantum_status"], registry.config["graph_status"], registry.config["llm_status"], registry.config["compliance_status"]],
        "top_features": registry.feature_importance[:15],
    }


@router.post("/score")
def score_transaction(transaction: TransactionInput) -> dict:
    request_start = time.perf_counter()
    raw_payload = transaction.model_dump()
    raw_payload["transaction_id"] = raw_payload.get("transaction_id") or f"LIVE-{int(datetime.now(timezone.utc).timestamp() * 1000)}"
    raw_payload = device_fingerprint_service.enrich(raw_payload)

    start = time.perf_counter()
    payload = baseline_service.resolve(raw_payload)
    baseline_ms = 1000 * (time.perf_counter() - start)

    model_result = registry.score(payload)
    start = time.perf_counter()
    assessment = rules.evaluate(payload, model_result)
    decision_ms = 1000 * (time.perf_counter() - start)

    decision_total_ms = 1000 * (time.perf_counter() - request_start)
    model_result["timings"]["cold_start_baseline_ms"] = round(baseline_ms, 4)
    model_result["timings"]["decision_engine_ms"] = round(decision_ms, 4)
    model_result["timings"]["decision_total_ms"] = round(decision_total_ms, 4)

    report_start = time.perf_counter()
    report = investigation_service.generate(payload, model_result, assessment)
    report_ms = 1000 * (time.perf_counter() - report_start)
    model_result["timings"]["report_generation_ms_async_path"] = round(report_ms, 4)

    created_case = case_service.create_from_assessment(payload["transaction_id"], payload, assessment, report)
    telemetry.record(model_result["timings"], assessment["decision"], model_result["shadow_invoked"])
    database.audit("TRANSACTION_SCORED", "SYSTEM", payload["transaction_id"], {
        "risk": model_result["fusion_score"], "decision": assessment["decision"], "fraud_type": assessment["fraud_type"],
    })

    explainability = None
    try:
        explainability = explainability_service.explain(
            model_result["enriched_features"],
            model_result["components"],
            model_result["fusion_score"],
        )
    except Exception:
        pass

    llm_copilot_result = None
    try:
        llm_copilot_result = llm_copilot.generate_investigation(
            payload,
            model_result["components"],
            {**assessment, "final_fraud_score": model_result["fusion_score"]},
        )
    except Exception:
        pass

    return {
        "transaction_id": payload["transaction_id"],
        "baseline": {"source": payload["baseline_source"], "avg_daily_spend": payload["avg_daily_spend"], "confidence": payload["baseline_confidence"], "peer_group": payload.get("peer_group")},
        "device_fingerprint": {"device_id": payload["device_id"], "hash_prefix": payload["device_fingerprint_hash"][:16], "raw_values_stored": False},
        "final_fraud_score": model_result["fusion_score"],
        "core_fraud_score": model_result["core_fusion_score"],
        "model_scores": model_result["components"],
        "quantum_shadow": {"invoked": model_result["shadow_invoked"], "reason": model_result["shadow_reason"]},
        "fusion_weights": registry.metrics["fusion_design"],
        "pipeline_timings_ms": model_result["timings"],
        **assessment,
        "investigation_report": report,
        "explainability": explainability,
        "llm_copilot": llm_copilot_result,
        "case": created_case,
        "model_disclosure": {
            "dataset": registry.metrics["dataset"],
            "quantum": registry.config["quantum_status"],
            "graph": registry.config["graph_status"],
            "llm": registry.config["llm_status"],
        },
    }


@router.get("/cases")
def cases(status: str | None = None) -> list[dict]:
    return case_service.list(status=status)


@router.get("/cases/{case_id}")
def case_detail(case_id: str) -> dict:
    item = case_service.get(case_id)
    if not item:
        raise HTTPException(status_code=404, detail="Case not found")
    return item


@router.patch("/cases/{case_id}")
def update_case(case_id: str, update: CaseUpdate) -> dict:
    item = case_service.update(case_id, update.model_dump())
    if not item:
        raise HTTPException(status_code=404, detail="Case not found")
    return item


@router.post("/feedback")
def feedback(item: FeedbackInput) -> dict:
    return case_service.add_feedback(item.transaction_id, item.label, item.analyst, item.notes)


@router.get("/feedback/summary")
def feedback_summary() -> dict:
    return case_service.feedback_summary()


@router.get("/monitoring/drift")
def drift_monitoring() -> dict:
    return drift_service.report()


@router.get("/monitoring/latency")
def latency_monitoring() -> dict:
    return {"runtime": telemetry.summary(), "training_benchmark": registry.metrics["latency"]}


@router.get("/security/compliance")
def compliance() -> dict:
    return {
        "status": "DESIGN_ALIGNMENT_NOT_CERTIFICATION",
        "controls": [
            {"framework": "RBI fraud-risk governance", "implementation": "audit trails, risk tiers, customer/admin alerts, investigator feedback"},
            {"framework": "PCI DSS", "implementation": "no card secrets stored in the prototype, least-data principle, TLS expected at deployment"},
            {"framework": "India DPDP Act / GDPR principles", "implementation": "data minimisation, purpose limitation, retention controls and exportable audit records"},
            {"framework": "OWASP API Security", "implementation": "strict validation, security headers, CORS allow-list and demo rate limiting"},
            {"framework": "Post-quantum roadmap", "implementation": "future migration plan for ML-KEM/ML-DSA; not implemented as transaction cryptography"},
        ],
        "disclaimer": "The code is a hackathon prototype and has not undergone bank, PCI or regulatory certification.",
    }


@router.get("/demo/scenarios")
def demo_scenarios() -> list[dict]:
    cases = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    selected_names = {"Normal transaction — should pass", "Multiple PIN attempts", "Everything failed"}
    selected = [case for case in cases if case.get("name") in selected_names]
    return selected if selected else cases[:3]


@router.get("/graph/network")
def graph_network(limit: int = Query(default=35, ge=5, le=100)) -> dict:
    return dashboard_service.graph_network(limit=limit)


@router.get("/graph/cache-status")
def graph_cache_status() -> dict:
    return graph_cache.status()


@router.get("/simulate/scenarios")
def simulate_scenarios() -> list[dict]:
    return get_scenarios()


@router.post("/simulate")
def simulate_attack(body: dict) -> dict:
    scenario_id = body.get("scenario_id", "account_takeover")
    overrides = body.get("overrides")
    try:
        result = run_simulation(
            scenario_id=scenario_id,
            overrides=overrides,
            registry=registry,
            rules_engine=rules,
            baseline_service=baseline_service,
            investigation_service=investigation_service,
            device_fingerprint_service=device_fingerprint_service,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    try:
        explanation = explainability_service.explain(
            result["payload_used"],
            result["model_scores"],
            result["final_fraud_score"],
        )
        result["explainability"] = explanation
    except Exception:
        result["explainability"] = None

    try:
        llm_report = llm_copilot.generate_investigation(
            result["payload_used"],
            result["model_scores"],
            {"final_fraud_score": result["final_fraud_score"], "decision": result["decision"],
             "risk_level": result["risk_level"], "fraud_type": result["fraud_type"],
             "fraud_type_confidence": result.get("fraud_type_confidence", 0),
             "evidence": result.get("evidence", [])},
        )
        result["llm_investigation"] = llm_report
    except Exception:
        result["llm_investigation"] = None

    return result


@router.post("/explain")
def explain_transaction(body: dict) -> dict:
    enriched = body.get("enriched_features", {})
    model_scores = body.get("model_scores", {})
    fusion_score = body.get("fusion_score", 0.0)
    return explainability_service.explain(enriched, model_scores, fusion_score)


@router.post("/llm/investigate")
def llm_investigate(body: dict) -> dict:
    transaction_data = body.get("transaction_data", {})
    model_scores = body.get("model_scores", {})
    assessment = body.get("assessment", {})
    return llm_copilot.generate_investigation(transaction_data, model_scores, assessment)


@router.get("/quantum/circuit")
def quantum_circuit() -> dict:
    return get_circuit_description()


@router.get("/quantum/feature-space")
def quantum_feature_space() -> dict:
    return get_feature_space_comparison()


@router.post("/quantum/state")
def quantum_state_snapshot(body: dict) -> dict:
    features = body.get("features", [1.0, 0.5, 0.1, 0.2])
    return get_quantum_state_snapshot(features)


@router.get("/score/enhanced")
def score_enhanced(transaction: TransactionInput = None) -> dict:
    return {"detail": "Use POST /api/score for full scoring with explainability and LLM copilot"}
