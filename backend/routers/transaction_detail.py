from __future__ import annotations

import ast
import csv
import io
import math
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.core.security import get_current_admin
from backend.database import get_db
from backend.models.account import Account
from backend.models.audit_log import AuditLog
from backend.models.customer import Customer
from backend.models.fraud_case import AdminUser, FraudCase, Notification
from backend.models.location_otp_biometric import (
    BiometricLog,
    OTPRecord,
    TransactionLocation,
)
from backend.models.transaction import Transaction
from backend.models.transaction_risk_detail import TransactionRiskDetail
from backend.services.audit_service import log_admin_action
from backend.services.rule_engine import evaluate_business_rules

router = APIRouter(prefix="/api/admin", tags=["admin-detail"])

# ---------------------------------------------------------------------------
# Fusion component weights (mirrors the ML pipeline)
# ---------------------------------------------------------------------------
FUSION_COMPONENTS = [
    {"name": "XGBoost (P_XGB)", "field": "xgboost_score", "weight": 0.26},
    {"name": "AutoEncoder (P_AE)", "field": "autoencoder_score", "weight": 0.25},
    {"name": "Graph AI (P_Graph)", "field": "graph_ai_score", "weight": 0.25},
    {"name": "Quantum QSVC (P_QSVC)", "field": "quantum_score", "weight": 0.24},
]

RISK_TIER_THRESHOLDS = [
    (0.90, "CRITICAL"),
    (0.75, "HIGH"),
    (0.30, "MEDIUM"),
    (0.0, "LOW"),
]


def _risk_tier_from_score(score: float) -> str:
    for threshold, tier in RISK_TIER_THRESHOLDS:
        if score >= threshold:
            return tier
    return "LOW"


def _is_nan_or_none(val: float | None) -> bool:
    if val is None:
        return True
    try:
        return math.isnan(float(val))
    except (TypeError, ValueError):
        return True


# ---------------------------------------------------------------------------
# Pydantic request models
# ---------------------------------------------------------------------------

class OverrideRequest(BaseModel):
    decision: str  # "APPROVE" | "BLOCK"
    reason: str


# ---------------------------------------------------------------------------
# Helper: load the full transaction with all relationships
# ---------------------------------------------------------------------------

async def _load_transaction(db: AsyncSession, transaction_id: str) -> Transaction:
    result = await db.execute(
        select(Transaction)
        .where(Transaction.transaction_id == transaction_id)
        .options(
            selectinload(Transaction.risk_details),
            selectinload(Transaction.sender_account)
            .selectinload(Account.customer),
            selectinload(Transaction.locations),
            selectinload(Transaction.otp_records),
            selectinload(Transaction.biometric_logs),
            selectinload(Transaction.fraud_case),
        )
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn


# ---------------------------------------------------------------------------
# 1. GET /transaction/{transaction_id}/detail
# ---------------------------------------------------------------------------

@router.get("/transaction/{transaction_id}/detail")
async def transaction_detail(
    transaction_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    txn = await _load_transaction(db, transaction_id)

    account = txn.sender_account
    customer = account.customer if account else None

    # ---- (a) Transaction Summary ----
    location = txn.locations[0] if txn.locations else None
    transaction_summary = {
        "id": str(txn.id),
        "transaction_id": txn.transaction_id,
        "amount": float(txn.amount),
        "currency": txn.currency,
        "transaction_type": txn.transaction_type,
        "merchant_name": txn.merchant_name,
        "merchant_category": txn.merchant_category,
        "merchant_risk_score": txn.merchant_risk_score,
        "receiver_name": txn.receiver_name,
        "receiver_upi_id": txn.receiver_upi_id,
        "sender_upi_id": txn.sender_upi_id,
        "status": txn.status,
        "risk_tier": txn.risk_tier,
        "final_risk_score": txn.final_risk_score,
        "fraud_category": txn.fraud_category,
        "decision": txn.decision,
        "processing_time_ms": txn.processing_time_ms,
        "description": txn.description,
        "initiated_at": str(txn.initiated_at) if txn.initiated_at else None,
        "completed_at": str(txn.completed_at) if txn.completed_at else None,
        "failed_at": str(txn.failed_at) if txn.failed_at else None,
    }

    customer_data = None
    if customer:
        customer_data = {
            "id": str(customer.id),
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "city": customer.city,
        }

    account_data = None
    if account:
        account_data = {
            "id": str(account.id),
            "account_number": account.account_number,
            "upi_id": account.upi_id,
            "balance": float(account.balance),
            "available_balance": float(account.available_balance),
            "credit_score": account.credit_score,
            "account_age_days": account.account_age_days,
            "risk_profile": account.risk_profile,
            "is_frozen": account.is_frozen,
            "freeze_reason": account.freeze_reason,
            "pin_attempts": account.pin_attempts,
        }

    device_info = None
    if location:
        device_info = {
            "ip_address": location.ip_address,
            "country": location.country,
            "state": location.state,
            "city": location.city,
            "latitude": location.latitude,
            "longitude": location.longitude,
            "isp": location.isp,
            "ip_risk_score": location.ip_risk_score,
            "is_vpn": location.is_vpn,
            "is_tor": location.is_tor,
            "is_trusted_location": location.is_trusted_location,
            "distance_from_home_km": location.distance_from_home_km,
        }

    # ---- (b) Fusion Score Breakdown ----
    rd = txn.risk_details
    fusion_components = []
    pre_sigmoid_sum = 0.0

    for comp in FUSION_COMPONENTS:
        raw_score = getattr(rd, comp["field"], None) if rd else None
        score_valid = not _is_nan_or_none(raw_score)

        # Quantum special handling
        if comp["field"] == "quantum_score" and rd and not rd.quantum_invoked:
            status = "NOT_INVOKED"
            weighted = 0.0
            error = None
        elif not score_valid or (raw_score is not None and not (0.0 <= float(raw_score) <= 1.0)):
            status = "FAILED"
            weighted = 0.0
            error = "Score not available"
        else:
            status = "OK"
            weighted = round(float(raw_score) * comp["weight"], 6)
            error = None

        fusion_components.append({
            "name": comp["name"],
            "score": float(raw_score) if score_valid else None,
            "weight": comp["weight"],
            "weighted": weighted,
            "status": status,
            "error": error,
        })
        if status == "OK":
            pre_sigmoid_sum += weighted

    bias = 0.0  # stored bias is always 0 in the pipeline
    fusion_breakdown = {
        "components": fusion_components,
        "bias": bias,
        "pre_sigmoid_sum": round(pre_sigmoid_sum + bias, 6),
        "final_risk_score": txn.final_risk_score,
        "risk_tier": txn.risk_tier,
        "quantum_invoked": rd.quantum_invoked if rd else False,
        "quantum_reason": rd.quantum_reason if rd else None,
    }

    # ---- (c) Rule Engine Results ----
    # Re-compute from stored features in TransactionRiskDetail
    rule_results = []
    rule_engine_score = rd.rule_engine_score if rd else 0.0

    # Build a features dict from the risk detail fields
    features_for_rules = {
        "amount": float(txn.amount),
        "avg_daily_spend": float(account.avg_daily_spend) if account else 1.0,
        "night_transaction": rd.night_transaction if rd else False,
        "merchant_risk": txn.merchant_risk_score,
        "transactions_10min": max(int(rd.velocity_risk * 10) if rd else 0, 0),
        "pin_attempts": account.pin_attempts if account else 0,
        "failed_attempts": 0,
        "impossible_travel": rd.impossible_travel if rd else False,
        "new_device": (rd.device_risk > 0.5) if rd else False,
        "distance_km": rd.distance_km if rd else 0.0,
        "is_trusted_device": not (rd.device_risk > 0.5) if rd else True,
        "is_trusted_location": not (rd.impossible_travel if rd else False),
        "hour": 12,
        "ip_risk": 0.1,
        "is_vpn": False,
    }
    if account:
        features_for_rules["amount_ratio"] = rd.amount_ratio if rd else 1.0

    rule_output = evaluate_business_rules(
        features_for_rules,
        {"pin_attempts": account.pin_attempts if account else 0},
    )

    # Build per-rule results
    amount_ratio = rd.amount_ratio if rd else float(txn.amount) / max(
        float(account.avg_daily_spend) if account else 1.0, 1.0
    )
    rule_results = [
        {
            "rule": "Amount Ratio Check",
            "passed": amount_ratio <= 1.5,
            "detail": f"Amount ratio: {amount_ratio:.2f}x (threshold: 1.5x)",
        },
        {
            "rule": "PIN Attempts",
            "passed": (account.pin_attempts if account else 0) == 0,
            "detail": f"Failed PIN attempts: {account.pin_attempts if account else 0}",
        },
        {
            "rule": "Trusted Device",
            "passed": not (rd.device_risk > 0.5) if rd else True,
            "detail": f"Device risk: {rd.device_risk:.2f}" if rd else "No risk detail",
        },
        {
            "rule": "Same City / Trusted Location",
            "passed": not (rd.impossible_travel if rd else False),
            "detail": f"Distance: {rd.distance_km:.0f}km, impossible travel: {rd.impossible_travel}" if rd else "No location data",
        },
        {
            "rule": "Merchant Risk",
            "passed": txn.merchant_risk_score < 0.3,
            "detail": f"Merchant risk score: {txn.merchant_risk_score:.2f}",
        },
        {
            "rule": "Velocity Check",
            "passed": rule_output["rule_score"] < 0.15 or amount_ratio <= 1.5,
            "detail": f"Velocity risk: {rd.velocity_risk:.2f}" if rd else "No velocity data",
        },
        {
            "rule": "Account Age",
            "passed": (account.account_age_days if account else 365) > 90,
            "detail": f"Account age: {account.account_age_days if account else 0} days",
        },
        {
            "rule": "Night Transaction",
            "passed": not (rd.night_transaction if rd else False),
            "detail": f"Night transaction: {rd.night_transaction}" if rd else "Unknown",
        },
        {
            "rule": "Distance / Impossible Travel",
            "passed": not (rd.impossible_travel if rd else False),
            "detail": f"{rd.distance_km:.0f}km from home, impossible: {rd.impossible_travel}" if rd else "No data",
        },
    ]

    rule_engine_tier = _risk_tier_from_score(rule_output["rule_score"])
    fusion_tier = txn.risk_tier
    tier_disagree = rule_engine_tier != fusion_tier
    deciding_factor = (
        "Rule engine" if tier_disagree and rule_output["force_high_risk"]
        else "Fusion model" if tier_disagree
        else "Both agree"
    )

    rule_engine_section = {
        "recomputed_score": rule_output["rule_score"],
        "fast_approve": rule_output["fast_approve"],
        "force_high_risk": rule_output["force_high_risk"],
        "rules": rule_results,
        "evidence_from_rules": rule_output["evidence"],
        "tier": rule_engine_tier,
        "deciding_factor": deciding_factor,
    }

    # ---- (d) Authentication Trail ----
    otp_records = []
    for o in (txn.otp_records or []):
        response_time = None
        if o.verified_at and o.generated_at:
            delta = o.verified_at - o.generated_at
            response_time = round(delta.total_seconds(), 1)
        otp_records.append({
            "generated_at": str(o.generated_at) if o.generated_at else None,
            "expires_at": str(o.expires_at) if o.expires_at else None,
            "is_verified": o.is_verified,
            "is_expired": o.is_expired,
            "attempt_count": o.attempt_count,
            "response_time_seconds": response_time,
            "failure_reason": o.failure_reason,
            "sent_to": o.sent_to,
        })

    biometric_logs = []
    for b in (txn.biometric_logs or []):
        biometric_logs.append({
            "biometric_type": b.biometric_type,
            "result": b.result,
            "confidence_score": b.confidence_score,
            "attempted_at": str(b.attempted_at) if b.attempted_at else None,
            "failure_reason": b.failure_reason,
        })

    device_fingerprint = None
    device_trust = None
    if location:
        device_fingerprint = {
            "ip_address": location.ip_address,
            "is_vpn": location.is_vpn,
            "is_tor": location.is_tor,
            "is_trusted_location": location.is_trusted_location,
        }
        device_trust = {
            "is_trusted": location.is_trusted_location,
            "ip_risk_score": location.ip_risk_score,
        }

    auth_trail = {
        "otp_records": otp_records,
        "biometric_logs": biometric_logs,
        "device_fingerprint": device_fingerprint,
        "device_trust": device_trust,
    }

    # ---- (e) Reasoning Summary ----
    evidence_list = _parse_evidence(rd.evidence if rd else None)
    reasoning = _build_reasoning_summary(
        evidence_list, rule_output, txn, account, rd, location,
    )

    # ---- (f) Actions Taken (timeline) ----
    actions_timeline = await _build_actions_timeline(db, txn, account, customer)

    # ---- (g) Raw Model Responses ----
    raw_model_responses = {}
    if rd:
        raw_model_responses = {
            "rule_engine_score": rd.rule_engine_score,
            "xgboost_score": rd.xgboost_score,
            "autoencoder_score": rd.autoencoder_score,
            "graph_ai_score": rd.graph_ai_score,
            "classical_svm_score": rd.classical_svm_score,
            "quantum_score": rd.quantum_score,
            "quantum_invoked": rd.quantum_invoked,
            "quantum_reason": rd.quantum_reason,
            "core_fusion_score": rd.core_fusion_score,
            "amount_ratio": rd.amount_ratio,
            "distance_km": rd.distance_km,
            "impossible_travel": rd.impossible_travel,
            "night_transaction": rd.night_transaction,
            "velocity_risk": rd.velocity_risk,
            "device_risk": rd.device_risk,
            "behavioral_risk": rd.behavioral_risk,
            "evidence": rd.evidence,
            "llm_report": rd.llm_report,
            "created_at": str(rd.created_at) if rd.created_at else None,
        }
    raw_model_responses["processing_time_ms"] = txn.processing_time_ms

    # ---- (h) Audit Log ----
    audit_result = await db.execute(
        select(AuditLog)
        .where(
            (AuditLog.transaction_id == txn.id)
            | (AuditLog.entity_id == str(txn.id))
            | (AuditLog.entity_id == txn.transaction_id)
        )
        .order_by(AuditLog.created_at.asc())
    )
    audit_logs_raw = audit_result.scalars().all()

    # Resolve admin names for actor field
    admin_ids = {log.admin_id for log in audit_logs_raw if log.admin_id}
    admin_name_map: dict[uuid.UUID, str] = {}
    if admin_ids:
        admin_result = await db.execute(
            select(AdminUser.id, AdminUser.full_name).where(AdminUser.id.in_(admin_ids))
        )
        for row in admin_result.all():
            admin_name_map[row[0]] = row[1]

    audit_log_entries = []
    for log in audit_logs_raw:
        audit_log_entries.append({
            "action": log.action,
            "entity_type": log.entity_type,
            "details": log.details,
            "created_at": str(log.created_at) if log.created_at else None,
            "actor": admin_name_map.get(log.admin_id, None) if log.admin_id else None,
        })

    # ---- Fraud case info ----
    fraud_case_data = None
    if txn.fraud_case:
        fc = txn.fraud_case
        fraud_case_data = {
            "case_number": fc.case_number,
            "case_type": fc.case_type,
            "severity": fc.severity,
            "status": fc.status,
            "amount_at_risk": float(fc.amount_at_risk),
            "created_at": str(fc.created_at) if fc.created_at else None,
        }

    # ---- Notifications ----
    notif_result = await db.execute(
        select(Notification).where(Notification.transaction_id == txn.id)
    )
    notifications = notif_result.scalars().all()
    notification_data = [
        {
            "type": n.type,
            "channel": n.channel,
            "title": n.title,
            "message": n.message,
            "sent_at": str(n.sent_at) if n.sent_at else None,
        }
        for n in notifications
    ]

    return {
        "transaction_summary": transaction_summary,
        "customer": customer_data,
        "account": account_data,
        "device_info": device_info,
        "fusion_breakdown": fusion_breakdown,
        "rule_engine": rule_engine_section,
        "authentication_trail": auth_trail,
        "reasoning_summary": reasoning,
        "actions_taken": actions_timeline,
        "raw_model_responses": raw_model_responses,
        "audit_log": audit_log_entries,
        "fraud_case": fraud_case_data,
        "notifications": notification_data,
    }


# ---------------------------------------------------------------------------
# 2. POST /transaction/{transaction_id}/override
# ---------------------------------------------------------------------------

@router.post("/transaction/{transaction_id}/override")
async def override_transaction(
    transaction_id: str,
    req: OverrideRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    if req.decision not in ("APPROVE", "BLOCK"):
        raise HTTPException(status_code=400, detail="Decision must be 'APPROVE' or 'BLOCK'")

    txn = await _load_transaction(db, transaction_id)
    account = txn.sender_account

    now = datetime.now(timezone.utc)

    if req.decision == "BLOCK":
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"
        txn.failed_at = now
        txn.risk_tier = "CRITICAL"

        if account:
            account.is_frozen = True
            account.freeze_reason = f"Admin override: {req.reason}"
            account.frozen_at = now

        # Create fraud case if not exists
        if not txn.fraud_case:
            import random
            import string
            case_number = "QB-CASE-" + "".join(random.choices(string.digits, k=8))
            customer = account.customer if account else None
            fraud_case = FraudCase(
                case_number=case_number,
                transaction_id=txn.id,
                customer_id=account.customer_id if account else txn.sender_account_id,
                case_type="ADMIN_OVERRIDE",
                severity="HIGH",
                status="OPEN",
                amount_at_risk=float(txn.amount),
                analyst_notes=f"Blocked by admin: {req.reason}",
            )
            db.add(fraud_case)

    elif req.decision == "APPROVE":
        txn.status = "COMPLETED"
        txn.decision = "APPROVE"
        txn.completed_at = now

        if account:
            account.balance = float(account.balance) - float(txn.amount)
            account.available_balance = float(account.available_balance) - float(txn.amount)
            account.total_debited = float(account.total_debited) + float(txn.amount)
            account.today_spend = float(account.today_spend) + float(txn.amount)

    # Audit log
    await log_admin_action(
        db,
        admin_id=admin.id,
        action=f"TRANSACTION_OVERRIDE_{req.decision}",
        entity_type="TRANSACTION",
        entity_id=txn.transaction_id,
        details={
            "decision": req.decision,
            "reason": req.reason,
            "previous_decision": txn.decision,
            "amount": float(txn.amount),
        },
    )

    await db.commit()
    await db.refresh(txn)

    return {
        "success": True,
        "transaction_id": txn.transaction_id,
        "decision": txn.decision,
        "status": txn.status,
        "risk_tier": txn.risk_tier,
        "account_frozen": account.is_frozen if account else False,
        "message": f"Transaction {txn.decision} by admin {admin.full_name}",
    }


# ---------------------------------------------------------------------------
# 3. GET /transaction/{transaction_id}/export
# ---------------------------------------------------------------------------

@router.get("/transaction/{transaction_id}/export")
async def export_transaction_csv(
    transaction_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    txn = await _load_transaction(db, transaction_id)

    account = txn.sender_account
    customer = account.customer if account else None
    rd = txn.risk_details
    location = txn.locations[0] if txn.locations else None

    # Fusion components
    fusion_scores = {}
    for comp in FUSION_COMPONENTS:
        raw = getattr(rd, comp["field"], None) if rd else None
        fusion_scores[comp["name"]] = float(raw) if not _is_nan_or_none(raw) else ""

    evidence_list = _parse_evidence(rd.evidence if rd else None)
    rule_output = evaluate_business_rules(
        {
            "amount": float(txn.amount),
            "avg_daily_spend": float(account.avg_daily_spend) if account else 1.0,
            "night_transaction": rd.night_transaction if rd else False,
            "merchant_risk": txn.merchant_risk_score,
            "transactions_10min": max(int(rd.velocity_risk * 10) if rd else 0, 0),
            "pin_attempts": account.pin_attempts if account else 0,
            "failed_attempts": 0,
            "impossible_travel": rd.impossible_travel if rd else False,
            "new_device": (rd.device_risk > 0.5) if rd else False,
            "distance_km": rd.distance_km if rd else 0.0,
            "is_trusted_device": not (rd.device_risk > 0.5) if rd else True,
            "is_trusted_location": not (rd.impossible_travel if rd else False),
            "hour": 12,
            "ip_risk": 0.1,
            "is_vpn": False,
        },
        {"pin_attempts": account.pin_attempts if account else 0},
    )

    # Notifications
    notif_result = await db.execute(
        select(Notification).where(Notification.transaction_id == txn.id)
    )
    notifications = notif_result.scalars().all()

    # Fraud case
    fraud_case = txn.fraud_case

    rows = [
        {
            "field": "Transaction ID",
            "value": txn.transaction_id,
        },
        {
            "field": "Amount",
            "value": str(float(txn.amount)),
        },
        {
            "field": "Currency",
            "value": txn.currency,
        },
        {
            "field": "Type",
            "value": txn.transaction_type,
        },
        {
            "field": "Sender UPI",
            "value": txn.sender_upi_id,
        },
        {
            "field": "Receiver UPI",
            "value": txn.receiver_upi_id,
        },
        {
            "field": "Receiver Name",
            "value": txn.receiver_name,
        },
        {
            "field": "Merchant",
            "value": txn.merchant_name,
        },
        {
            "field": "Merchant Category",
            "value": txn.merchant_category,
        },
        {
            "field": "Status",
            "value": txn.status,
        },
        {
            "field": "Decision",
            "value": txn.decision,
        },
        {
            "field": "Risk Tier",
            "value": txn.risk_tier,
        },
        {
            "field": "Final Risk Score",
            "value": str(txn.final_risk_score),
        },
        {
            "field": "Fraud Category",
            "value": txn.fraud_category or "",
        },
        {
            "field": "Customer Name",
            "value": customer.full_name if customer else "",
        },
        {
            "field": "Customer Email",
            "value": customer.email if customer else "",
        },
        {
            "field": "Customer City",
            "value": customer.city if customer else "",
        },
        {
            "field": "Account Number",
            "value": account.account_number if account else "",
        },
        {
            "field": "Balance",
            "value": str(float(account.balance)) if account else "",
        },
        {
            "field": "Credit Score",
            "value": str(account.credit_score) if account else "",
        },
        {
            "field": "Account Age (days)",
            "value": str(account.account_age_days) if account else "",
        },
        {
            "field": "XGBoost Score",
            "value": str(fusion_scores.get("XGBoost (P_XGB)", "")),
        },
        {
            "field": "AutoEncoder Score",
            "value": str(fusion_scores.get("AutoEncoder (P_AE)", "")),
        },
        {
            "field": "Graph AI Score",
            "value": str(fusion_scores.get("Graph AI (P_Graph)", "")),
        },
        {
            "field": "Quantum QSVC Score",
            "value": str(fusion_scores.get("Quantum QSVC (P_QSVC)", "")),
        },
        {
            "field": "Rule Engine Score",
            "value": str(rd.rule_engine_score) if rd else "",
        },
        {
            "field": "Core Fusion Score",
            "value": str(rd.core_fusion_score) if rd else "",
        },
        {
            "field": "Distance (km)",
            "value": str(rd.distance_km) if rd else "",
        },
        {
            "field": "Impossible Travel",
            "value": str(rd.impossible_travel) if rd else "",
        },
        {
            "field": "Amount Ratio",
            "value": str(rd.amount_ratio) if rd else "",
        },
        {
            "field": "Evidence",
            "value": "; ".join(evidence_list),
        },
        {
            "field": "Rule Engine Evidence",
            "value": "; ".join(rule_output["evidence"]),
        },
        {
            "field": "Processing Time (ms)",
            "value": str(txn.processing_time_ms),
        },
        {
            "field": "Initiated At",
            "value": str(txn.initiated_at) if txn.initiated_at else "",
        },
        {
            "field": "Completed At",
            "value": str(txn.completed_at) if txn.completed_at else "",
        },
        {
            "field": "Fraud Case",
            "value": fraud_case.case_number if fraud_case else "",
        },
        {
            "field": "Notifications Sent",
            "value": str(len(notifications)),
        },
        {
            "field": "IP Address",
            "value": location.ip_address if location else "",
        },
        {
            "field": "VPN Detected",
            "value": str(location.is_vpn) if location else "",
        },
    ]

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["field", "value"])
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)

    filename = f"transaction_{txn.transaction_id}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _parse_evidence(evidence_str: str | None) -> list[str]:
    """Parse the stringified Python list stored in TransactionRiskDetail.evidence."""
    if not evidence_str:
        return []
    try:
        parsed = ast.literal_eval(evidence_str)
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    except (ValueError, SyntaxError):
        pass
    # Fallback: return the raw string as a single item
    return [evidence_str]


def _build_reasoning_summary(
    evidence_list: list[str],
    rule_output: dict,
    txn: Transaction,
    account: Account | None,
    rd: TransactionRiskDetail | None,
    location: TransactionLocation | None,
) -> list[str]:
    """Build plain-language reasoning from evidence, rules, and model scores."""
    reasons: list[str] = []

    # Start with evidence items
    for ev in evidence_list:
        reasons.append(ev)

    # Rule engine highlights
    if rule_output["fast_approve"]:
        reasons.append("Rule engine fast-approved: low risk across all checks")
    if rule_output["force_high_risk"]:
        reasons.append("Rule engine flagged force-high-risk condition")

    # Model component highlights
    if rd:
        if rd.xgboost_score > 0.7:
            reasons.append(f"XGBoost flagged high-risk ({rd.xgboost_score:.0%})")
        if rd.autoencoder_score > 0.7:
            reasons.append(f"AutoEncoder flagged high-risk ({rd.autoencoder_score:.0%})")
        if rd.graph_ai_score > 0.7:
            reasons.append(f"Graph AI flagged high-risk ({rd.graph_ai_score:.0%})")
        if rd.quantum_invoked and rd.quantum_score is not None and rd.quantum_score > 0.7:
            reasons.append(f"Quantum QSVC flagged high-risk ({rd.quantum_score:.0%})")
        if rd.impossible_travel:
            reasons.append(f"Impossible travel: {rd.distance_km:.0f}km from home")

    # Account actions
    if account and account.is_frozen:
        reasons.append(f"Account frozen automatically: {account.freeze_reason}")

    # Fraud case
    if txn.fraud_case:
        reasons.append(
            f"Fraud case {txn.fraud_case.case_number} created ({txn.fraud_case.severity})"
        )

    # Final decision
    if txn.decision in ("BLOCK_AND_FREEZE", "FRAUD_BLOCKED"):
        reasons.append("Final decision: Transaction blocked and account frozen")
    elif txn.decision in ("APPROVE",):
        reasons.append("Final decision: Transaction approved")
    elif txn.decision in ("REQUIRE_OTP", "REQUIRE_BIOMETRIC"):
        reasons.append(f"Final decision: Additional verification required ({txn.decision})")

    return reasons


async def _build_actions_timeline(
    db: AsyncSession,
    txn: Transaction,
    account: Account | None,
    customer: Customer | None,
) -> list[dict]:
    """Build an ordered timeline of actions taken for this transaction."""
    timeline: list[dict] = []

    # Transaction initiated
    if txn.initiated_at:
        timeline.append({
            "event": "Transaction Initiated",
            "timestamp": str(txn.initiated_at),
            "details": f"Rs.{float(txn.amount):,.0f} to {txn.receiver_name}",
        })

    # OTP events
    for o in (txn.otp_records or []):
        if o.generated_at:
            timeline.append({
                "event": "OTP Generated",
                "timestamp": str(o.generated_at),
                "details": f"Sent to {o.sent_to}, expires {o.expires_at}",
            })
        if o.verified_at:
            timeline.append({
                "event": "OTP Verified",
                "timestamp": str(o.verified_at),
                "details": f"Attempts: {o.attempt_count}",
            })
        elif o.is_expired:
            timeline.append({
                "event": "OTP Expired",
                "timestamp": str(o.expires_at) if o.expires_at else None,
                "details": o.failure_reason or "OTP expired",
            })

    # Biometric events
    for b in (txn.biometric_logs or []):
        if b.attempted_at:
            timeline.append({
                "event": f"Biometric ({b.biometric_type})",
                "timestamp": str(b.attempted_at),
                "details": f"Result: {b.result}, Confidence: {b.confidence_score:.2f}",
            })

    # Account frozen
    if account and account.is_frozen and account.frozen_at:
        timeline.append({
            "event": "Account Frozen",
            "timestamp": str(account.frozen_at),
            "details": account.freeze_reason or "Frozen",
        })

    # Notifications
    notif_result = await db.execute(
        select(Notification).where(Notification.transaction_id == txn.id)
    )
    notifications = notif_result.scalars().all()
    for n in notifications:
        if n.sent_at:
            timeline.append({
                "event": f"Notification Sent ({n.type})",
                "timestamp": str(n.sent_at),
                "details": n.title,
            })

    # Fraud case
    if txn.fraud_case:
        fc = txn.fraud_case
        timeline.append({
            "event": "Fraud Case Created",
            "timestamp": str(fc.created_at) if fc.created_at else None,
            "details": f"Case {fc.case_number} ({fc.severity})",
        })
        if fc.resolved_at:
            timeline.append({
                "event": "Case Resolved",
                "timestamp": str(fc.resolved_at),
                "details": fc.resolution or "Resolved",
            })

    # Audit logs
    audit_result = await db.execute(
        select(AuditLog)
        .where(
            (AuditLog.transaction_id == txn.id)
            | (AuditLog.entity_id == txn.transaction_id)
        )
        .order_by(AuditLog.created_at.asc())
    )
    for log in audit_result.scalars().all():
        if log.created_at:
            timeline.append({
                "event": log.action.replace("_", " ").title(),
                "timestamp": str(log.created_at),
                "details": str(log.details) if log.details else "",
            })

    # Completed / Failed
    if txn.completed_at:
        timeline.append({
            "event": "Transaction Completed",
            "timestamp": str(txn.completed_at),
            "details": f"Decision: {txn.decision}",
        })
    if txn.failed_at:
        timeline.append({
            "event": "Transaction Failed",
            "timestamp": str(txn.failed_at),
            "details": f"Status: {txn.status}",
        })

    # Sort chronologically
    timeline.sort(key=lambda x: x["timestamp"] or "")
    for i, item in enumerate(timeline):
        item["step"] = i + 1

    return timeline


# ---------------------------------------------------------------------------
# 4. GET /validation/report
# ---------------------------------------------------------------------------

@router.get("/validation/report")
async def validation_report(
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    from backend.services.validation_service import generate_validation_report
    report = await generate_validation_report(db)
    return report
