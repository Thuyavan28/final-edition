from __future__ import annotations

import uuid
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import get_current_admin
from backend.database import get_db
from backend.models.account import Account
from backend.models.audit_log import AuditLog
from backend.models.customer import Customer
from backend.models.fraud_case import AdminUser, AnalystFeedback, FraudCase
from backend.models.transaction import Transaction
from backend.models.transaction_risk_detail import TransactionRiskDetail
from backend.models.location_otp_biometric import OTPRecord, BiometricLog, TransactionLocation
from backend.services.audit_service import log_admin_action
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/api/admin", tags=["admin"])


class CaseUpdateRequest(BaseModel):
    status: str | None = None
    assigned_to: str | None = None
    analyst_notes: str | None = None
    analyst_label: str | None = None
    resolution: str | None = None


class FeedbackRequest(BaseModel):
    case_id: uuid.UUID
    label: str
    notes: str = ""


@router.get("/dashboard/stats")
async def dashboard_stats(admin: AdminUser = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    total_customers = (await db.execute(select(func.count(Customer.id)))).scalar() or 0
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    today_txns = (await db.execute(select(func.count(Transaction.id)).where(Transaction.initiated_at >= today_start))).scalar() or 0
    normal_txns = (await db.execute(select(func.count(Transaction.id)).where(Transaction.initiated_at >= today_start, Transaction.decision == "APPROVE"))).scalar() or 0
    suspicious_txns = (await db.execute(select(func.count(Transaction.id)).where(Transaction.initiated_at >= today_start, Transaction.decision.in_(["REQUIRE_OTP", "REQUIRE_BIOMETRIC", "OTP_REQUIRED", "BIOMETRIC_REQUIRED"])))).scalar() or 0
    fraud_blocked = (await db.execute(select(func.count(Transaction.id)).where(Transaction.initiated_at >= today_start, Transaction.status == "FRAUD_BLOCKED"))).scalar() or 0
    frozen_accounts = (await db.execute(select(func.count(Account.id)).where(Account.is_frozen == True))).scalar() or 0
    pending_otp = (await db.execute(select(func.count(Transaction.id)).where(Transaction.status.in_(["PENDING_OTP", "PENDING_BIOMETRIC"])))).scalar() or 0
    today_revenue = (await db.execute(select(func.coalesce(func.sum(Transaction.amount), 0)).where(Transaction.initiated_at >= today_start, Transaction.status == "COMPLETED"))).scalar() or 0

    yesterday_start = today_start - timedelta(days=1)
    yesterday_txns = (await db.execute(select(func.count(Transaction.id)).where(Transaction.initiated_at >= yesterday_start, Transaction.initiated_at < today_start))).scalar() or 0
    txn_trend = ((today_txns - yesterday_txns) / max(yesterday_txns, 1)) * 100

    return {
        "total_customers": total_customers,
        "today_transactions": today_txns,
        "normal_transactions": normal_txns,
        "suspicious_transactions": suspicious_txns,
        "fraud_blocked": fraud_blocked,
        "frozen_accounts": frozen_accounts,
        "pending_otp": pending_otp,
        "today_revenue": float(today_revenue),
        "transaction_trend": round(txn_trend, 1),
    }


@router.get("/transactions")
async def admin_transactions(
    limit: int = 50,
    status: str = "all",
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(Transaction).options(
        selectinload(Transaction.sender_account).selectinload(Account.customer)
    ).order_by(Transaction.initiated_at.desc())
    if status != "all":
        query = query.where(Transaction.status == status.upper())
    query = query.limit(limit)
    result = await db.execute(query)
    txns = result.scalars().all()

    enriched = []
    for tx in txns:
        customer = tx.sender_account.customer if tx.sender_account and hasattr(tx.sender_account, 'customer') else None
        enriched.append({
            "id": str(tx.id),
            "transaction_id": tx.transaction_id,
            "amount": float(tx.amount),
            "merchant_name": tx.merchant_name,
            "merchant_category": tx.merchant_category,
            "receiver_name": tx.receiver_name,
            "status": tx.status,
            "risk_tier": tx.risk_tier,
            "final_risk_score": tx.final_risk_score,
            "fraud_category": tx.fraud_category,
            "decision": tx.decision,
            "customer_name": customer.full_name if customer else "Unknown",
            "customer_city": customer.city if customer else "",
            "initiated_at": str(tx.initiated_at) if tx.initiated_at else None,
            "completed_at": str(tx.completed_at) if tx.completed_at else None,
        })
    return {"transactions": enriched}


@router.get("/transaction/{transaction_id}")
async def admin_transaction_detail(
    transaction_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Transaction)
        .where(Transaction.transaction_id == transaction_id)
        .options(
            selectinload(Transaction.risk_details),
            selectinload(Transaction.sender_account).selectinload(Account.customer),
        )
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    customer = txn.sender_account.customer if txn.sender_account and hasattr(txn.sender_account, 'customer') else None
    account = txn.sender_account

    risk_detail = None
    if txn.risk_details:
        rd = txn.risk_details
        risk_detail = {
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
        }

    loc_result = await db.execute(select(TransactionLocation).where(TransactionLocation.transaction_id == txn.id))
    location = loc_result.scalar_one_or_none()
    location_data = None
    if location:
        location_data = {
            "ip_address": location.ip_address,
            "country": location.country,
            "state": location.state,
            "city": location.city,
            "latitude": location.latitude,
            "longitude": location.longitude,
            "ip_risk_score": location.ip_risk_score,
            "is_vpn": location.is_vpn,
            "is_tor": location.is_tor,
            "is_trusted_location": location.is_trusted_location,
            "distance_from_home_km": location.distance_from_home_km,
        }

    otp_result = await db.execute(select(OTPRecord).where(OTPRecord.transaction_id == txn.id))
    otp_records = otp_result.scalars().all()

    bio_result = await db.execute(select(BiometricLog).where(BiometricLog.transaction_id == txn.id))
    bio_logs = bio_result.scalars().all()

    fraud_result = await db.execute(select(FraudCase).where(FraudCase.transaction_id == txn.id))
    fraud_case = fraud_result.scalar_one_or_none()
    fraud_data = None
    if fraud_case:
        fraud_data = {
            "id": str(fraud_case.id),
            "case_number": fraud_case.case_number,
            "case_type": fraud_case.case_type,
            "severity": fraud_case.severity,
            "status": fraud_case.status,
            "assigned_to": fraud_case.assigned_to,
            "amount_at_risk": float(fraud_case.amount_at_risk),
            "llm_report": fraud_case.llm_report,
            "evidence_summary": fraud_case.evidence_summary,
            "analyst_notes": fraud_case.analyst_notes,
            "analyst_label": fraud_case.analyst_label,
            "resolution": fraud_case.resolution,
            "created_at": str(fraud_case.created_at) if fraud_case.created_at else None,
            "resolved_at": str(fraud_case.resolved_at) if fraud_case.resolved_at else None,
        }

    return {
        "transaction": {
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
            "initiated_at": str(txn.initiated_at) if txn.initiated_at else None,
            "completed_at": str(txn.completed_at) if txn.completed_at else None,
            "failed_at": str(txn.failed_at) if txn.failed_at else None,
        },
        "customer": {
            "id": str(customer.id) if customer else None,
            "full_name": customer.full_name if customer else "Unknown",
            "email": customer.email if customer else "",
            "phone": customer.phone if customer else "",
            "city": customer.city if customer else "",
        } if customer else None,
        "account": {
            "account_number": account.account_number if account else "",
            "upi_id": account.upi_id if account else "",
            "balance": float(account.balance) if account else 0,
            "avg_daily_spend": float(account.avg_daily_spend) if account else 0,
            "account_age_days": account.account_age_days if account else 0,
            "credit_score": account.credit_score if account else 0,
            "risk_profile": account.risk_profile if account else "UNKNOWN",
            "is_frozen": account.is_frozen if account else False,
            "freeze_reason": account.freeze_reason if account else None,
            "pin_attempts": account.pin_attempts if account else 0,
        } if account else None,
        "risk_details": risk_detail,
        "location": location_data,
        "otp_records": [
            {
                "generated_at": str(o.generated_at) if o.generated_at else None,
                "expires_at": str(o.expires_at) if o.expires_at else None,
                "is_verified": o.is_verified,
                "is_expired": o.is_expired,
                "attempt_count": o.attempt_count,
                "max_attempts": o.max_attempts,
                "failure_reason": o.failure_reason,
            }
            for o in otp_records
        ],
        "biometric_logs": [
            {
                "biometric_type": b.biometric_type,
                "result": b.result,
                "confidence_score": b.confidence_score,
                "attempt_number": b.attempt_number,
                "attempted_at": str(b.attempted_at) if b.attempted_at else None,
                "failure_reason": b.failure_reason,
            }
            for b in bio_logs
        ],
        "fraud_case": fraud_data,
    }


@router.get("/customers")
async def admin_customers(
    search: str = "",
    page: int = 1,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(Customer).options(
        selectinload(Customer.accounts)
    )
    if search:
        query = query.where(or_(Customer.full_name.ilike(f"%{search}%"), Customer.email.ilike(f"%{search}%"), Customer.phone.ilike(f"%{search}%")))
    query = query.offset((page - 1) * 20).limit(20)
    result = await db.execute(query)
    customers = result.scalars().unique().all()

    enriched = []
    for c in customers:
        account = c.accounts[0] if c.accounts else None
        txn_count_result = await db.execute(
            select(func.count(Transaction.id)).where(Transaction.sender_account_id == account.id) if account else select(func.count(Transaction.id)).where(Transaction.id == -1)
        )
        txn_count = txn_count_result.scalar() or 0

        enriched.append({
            "id": str(c.id),
            "full_name": c.full_name,
            "email": c.email,
            "phone": c.phone,
            "city": c.city,
            "state": c.state if hasattr(c, 'state') else "",
            "kyc_status": c.kyc_status,
            "is_active": c.is_active,
            "created_at": str(c.created_at) if hasattr(c, 'created_at') and c.created_at else "",
            "account_number": account.account_number if account else "",
            "balance": float(account.balance) if account else 0,
            "upi_id": account.upi_id if account else "",
            "risk_profile": account.risk_profile if account else "UNKNOWN",
            "credit_score": account.credit_score if account else 0,
            "avg_daily_spend": float(account.avg_daily_spend) if account and account.avg_daily_spend else 0,
            "is_frozen": account.is_frozen if account else False,
            "freeze_reason": account.freeze_reason if account and hasattr(account, 'freeze_reason') else "",
            "transaction_count": txn_count,
        })
    return {"customers": enriched}


@router.get("/customer/{customer_id}")
async def admin_customer_detail(
    customer_id: uuid.UUID,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    cust_result = await db.execute(select(Customer).where(Customer.id == customer_id))
    customer = cust_result.scalar_one_or_none()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    acc_result = await db.execute(select(Account).where(Account.customer_id == customer.id))
    accounts = acc_result.scalars().all()

    recent_txns = []
    for a in accounts:
        txn_result = await db.execute(
            select(Transaction).where(Transaction.sender_account_id == a.id)
            .order_by(Transaction.initiated_at.desc()).limit(10)
        )
        for tx in txn_result.scalars().all():
            recent_txns.append({
                "transaction_id": tx.transaction_id,
                "amount": float(tx.amount),
                "merchant_name": tx.merchant_name,
                "status": tx.status,
                "decision": tx.decision,
                "final_risk_score": float(tx.final_risk_score) if tx.final_risk_score else 0,
                "initiated_at": str(tx.initiated_at) if tx.initiated_at else "",
            })

    txn_count_result = await db.execute(select(func.count(Transaction.id)).where(Transaction.sender_account_id == accounts[0].id) if accounts else select(func.count(Transaction.id)).where(Transaction.id == -1))
    total_txns = txn_count_result.scalar() or 0

    total_spent_result = await db.execute(
        select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.sender_account_id == accounts[0].id,
            Transaction.status == "COMPLETED"
        ) if accounts else select(func.coalesce(func.sum(Transaction.amount), 0)).where(Transaction.id == -1)
    )
    total_spent = float(total_spent_result.scalar() or 0)

    return {
        "customer": {
            "id": str(customer.id),
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "city": customer.city,
            "state": customer.state if hasattr(customer, 'state') else "",
            "kyc_status": customer.kyc_status,
            "is_active": customer.is_active,
            "created_at": str(customer.created_at) if hasattr(customer, 'created_at') and customer.created_at else "",
        },
        "accounts": [
            {
                "id": str(a.id),
                "account_number": a.account_number,
                "upi_id": a.upi_id,
                "balance": float(a.balance),
                "is_frozen": a.is_frozen,
                "freeze_reason": a.freeze_reason if hasattr(a, 'freeze_reason') else "",
                "risk_profile": a.risk_profile,
                "credit_score": a.credit_score if hasattr(a, 'credit_score') else 0,
                "avg_daily_spend": float(a.avg_daily_spend) if a.avg_daily_spend else 0,
                "transaction_count": total_txns,
                "total_spent": total_spent,
            }
            for a in accounts
        ],
        "recent_transactions": sorted(recent_txns, key=lambda x: x["initiated_at"], reverse=True)[:10],
    }


@router.get("/cases")
async def admin_cases(
    status: str = "OPEN",
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(FraudCase).options(
        selectinload(FraudCase.customer)
    ).order_by(FraudCase.created_at.desc())
    if status and status != "ALL":
        query = query.where(FraudCase.status == status)
    result = await db.execute(query.limit(100))
    cases = result.scalars().all()

    enriched = []
    for fc in cases:
        enriched.append({
            "id": str(fc.id),
            "case_number": fc.case_number,
            "transaction_id": str(fc.transaction_id),
            "customer_name": fc.customer.full_name if fc.customer else "Unknown",
            "case_type": fc.case_type,
            "severity": fc.severity,
            "status": fc.status,
            "assigned_to": fc.assigned_to,
            "amount_at_risk": float(fc.amount_at_risk),
            "analyst_label": fc.analyst_label,
            "created_at": str(fc.created_at) if fc.created_at else None,
        })
    return {"cases": enriched}


@router.get("/case/{case_id}")
async def admin_case_detail(
    case_id: uuid.UUID,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(FraudCase)
        .where(FraudCase.id == case_id)
        .options(selectinload(FraudCase.customer), selectinload(FraudCase.feedback))
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    feedback_list = case.feedback or []

    return {
        "case": {
            "id": str(case.id),
            "case_number": case.case_number,
            "transaction_id": str(case.transaction_id),
            "case_type": case.case_type,
            "severity": case.severity,
            "status": case.status,
            "assigned_to": case.assigned_to,
            "amount_at_risk": float(case.amount_at_risk),
            "llm_report": case.llm_report,
            "evidence_summary": case.evidence_summary,
            "analyst_notes": case.analyst_notes,
            "analyst_label": case.analyst_label,
            "resolution": case.resolution,
            "created_at": str(case.created_at) if case.created_at else None,
            "resolved_at": str(case.resolved_at) if case.resolved_at else None,
        },
        "customer": {"full_name": case.customer.full_name if case.customer else "Unknown"} if case.customer else None,
        "feedback": [
            {"label": f.label, "notes": f.notes, "created_at": str(f.created_at) if f.created_at else None}
            for f in feedback_list
        ],
    }


@router.patch("/case/{case_id}")
async def update_case(
    case_id: uuid.UUID,
    req: CaseUpdateRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(FraudCase).where(FraudCase.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    if req.status:
        case.status = req.status
    if req.assigned_to:
        case.assigned_to = req.assigned_to
    if req.analyst_notes:
        case.analyst_notes = req.analyst_notes
    if req.analyst_label:
        case.analyst_label = req.analyst_label
    if req.resolution:
        case.resolution = req.resolution
        case.resolved_at = datetime.now(timezone.utc)
    case.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"success": True, "message": "Case updated"}


@router.post("/feedback")
async def submit_feedback(
    req: FeedbackRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    feedback = AnalystFeedback(
        case_id=req.case_id,
        analyst_id=admin.id,
        label=req.label,
        notes=req.notes,
    )
    db.add(feedback)
    await db.commit()
    return {"success": True, "message": "Feedback submitted"}


@router.get("/analytics")
async def admin_analytics(
    from_date: str = "",
    to_date: str = "",
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    result = await db.execute(
        select(Transaction).where(Transaction.initiated_at >= thirty_days_ago).order_by(Transaction.initiated_at)
    )
    txns = result.scalars().all()

    daily_stats: dict[str, dict] = {}
    category_counts: dict[str, int] = {}
    decision_counts: dict[str, int] = {}
    risk_scores: list[float] = []

    for tx in txns:
        day = str(tx.initiated_at.date()) if tx.initiated_at else "unknown"
        if day not in daily_stats:
            daily_stats[day] = {"total": 0, "fraud": 0, "normal": 0, "revenue": 0}
        daily_stats[day]["total"] += 1
        if tx.status == "FRAUD_BLOCKED":
            daily_stats[day]["fraud"] += 1
        else:
            daily_stats[day]["normal"] += 1
        daily_stats[day]["revenue"] += float(tx.amount) if tx.status == "COMPLETED" else 0

        cat = tx.fraud_category or "NO_FRAUD"
        category_counts[cat] = category_counts.get(cat, 0) + 1
        dec = tx.decision or "PENDING"
        decision_counts[dec] = decision_counts.get(dec, 0) + 1
        risk_scores.append(tx.final_risk_score)

    avg_risk = sum(risk_scores) / max(len(risk_scores), 1)

    return {
        "daily_stats": daily_stats,
        "category_counts": category_counts,
        "decision_counts": decision_counts,
        "average_risk_score": round(avg_risk, 4),
        "total_transactions": len(txns),
        "fraud_rate": round(sum(1 for tx in risk_scores if tx > 0.7) / max(len(risk_scores), 1) * 100, 2),
    }


@router.get("/model/metrics")
async def model_metrics(admin: AdminUser = Depends(get_current_admin)):
    import json
    from pathlib import Path
    metrics_path = Path(__file__).resolve().parent.parent.parent / "trained_models" / "metrics.json"
    if metrics_path.exists():
        return json.loads(metrics_path.read_text(encoding="utf-8"))
    return {"error": "Metrics file not found"}


@router.get("/system/health")
async def system_health(admin: AdminUser = Depends(get_current_admin), db: AsyncSession = Depends(get_db)):
    from backend.services.scoring_service import scoring_service
    from backend.services.websocket_manager import manager

    try:
        await db.execute(select(func.count(Customer.id)))
        db_status = "connected"
    except Exception:
        db_status = "error"

    return {
        "database": db_status,
        "ml_models": "loaded" if not scoring_service.demo_mode else "demo_mode",
        "websocket_connections": manager.connection_count,
        "api_health": "healthy",
    }


class AccountActionRequest(BaseModel):
    reason: str = ""


@router.post("/account/{account_id}/unfreeze")
async def unfreeze_account(
    account_id: uuid.UUID,
    req: AccountActionRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    if not account.is_frozen:
        return {"success": True, "message": "Account is already active"}
    account.is_frozen = False
    account.freeze_reason = None
    account.frozen_at = None
    account.is_active = True
    await db.commit()
    return {"success": True, "message": f"Account {account.account_number} unfrozen by {admin.full_name}"}


@router.post("/account/{account_id}/block")
async def permanently_block_account(
    account_id: uuid.UUID,
    req: AccountActionRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.id == account_id))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account.is_frozen = True
    account.freeze_reason = f"PERMANENTLY BLOCKED by {admin.full_name}: {req.reason or 'No reason provided'}"
    account.frozen_at = datetime.now(timezone.utc)
    account.is_active = False
    await db.commit()
    return {"success": True, "message": f"Account {account.account_number} permanently blocked"}


@router.get("/analytics/heatmap")
async def analytics_heatmap(
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    result = await db.execute(
        select(Transaction).where(Transaction.initiated_at >= thirty_days_ago)
    )
    txns = result.scalars().all()

    heatmap: dict[str, dict[int, int]] = {}
    for day_name in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]:
        heatmap[day_name] = {h: 0 for h in range(24)}

    for tx in txns:
        if tx.initiated_at:
            day_idx = tx.initiated_at.weekday()
            day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            hour = tx.initiated_at.hour
            if tx.status == "FRAUD_BLOCKED":
                heatmap[day_names[day_idx]][hour] = heatmap[day_names[day_idx]].get(hour, 0) + 1

    return {"heatmap": heatmap}


@router.get("/analytics/model-confidence")
async def analytics_model_confidence(
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    result = await db.execute(
        select(TransactionRiskDetail)
        .join(Transaction, Transaction.id == TransactionRiskDetail.transaction_id)
        .where(Transaction.initiated_at >= thirty_days_ago)
    )
    details = result.scalars().all()

    model_scores = {
        "xgboost": [], "autoencoder": [], "graph_ai": [],
        "classical_svm": [], "core_fusion": [], "rule_engine": [],
    }
    for d in details:
        if d.xgboost_score is not None:
            model_scores["xgboost"].append(float(d.xgboost_score))
        if d.autoencoder_score is not None:
            model_scores["autoencoder"].append(float(d.autoencoder_score))
        if d.graph_ai_score is not None:
            model_scores["graph_ai"].append(float(d.graph_ai_score))
        if d.classical_svm_score is not None:
            model_scores["classical_svm"].append(float(d.classical_svm_score))
        if d.core_fusion_score is not None:
            model_scores["core_fusion"].append(float(d.core_fusion_score))
        if d.rule_engine_score is not None:
            model_scores["rule_engine"].append(float(d.rule_engine_score))

    result_data = {}
    for model, scores in model_scores.items():
        if scores:
            result_data[model] = {
                "mean": round(sum(scores) / len(scores), 4),
                "min": round(min(scores), 4),
                "max": round(max(scores), 4),
                "count": len(scores),
            }
        else:
            result_data[model] = {"mean": 0, "min": 0, "max": 0, "count": 0}

    return {"model_confidence": result_data}


@router.get("/audit-logs")
async def admin_audit_logs(
    limit: int = 50,
    action: str = "",
    entity_type: str = "",
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    if action:
        query = query.where(AuditLog.action == action)
    if entity_type:
        query = query.where(AuditLog.entity_type == entity_type)
    query = query.limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()

    enriched = []
    for log in logs:
        enriched.append({
            "id": str(log.id),
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "admin_id": str(log.admin_id) if log.admin_id else None,
            "customer_id": str(log.customer_id) if log.customer_id else None,
            "transaction_id": str(log.transaction_id) if log.transaction_id else None,
            "ip_address": log.ip_address,
            "details": log.details,
            "created_at": str(log.created_at) if log.created_at else None,
        })
    return {"audit_logs": enriched}


@router.get("/transaction/{transaction_id}/timeline")
async def transaction_timeline(
    transaction_id: str,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Transaction)
        .where(Transaction.transaction_id == transaction_id)
        .options(
            selectinload(Transaction.risk_details),
            selectinload(Transaction.sender_account).selectinload(Account.customer),
        )
    )
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    otp_result = await db.execute(
        select(OTPRecord).where(OTPRecord.transaction_id == txn.id).order_by(OTPRecord.generated_at)
    )
    otp_records = otp_result.scalars().all()

    bio_result = await db.execute(
        select(BiometricLog).where(BiometricLog.transaction_id == txn.id).order_by(BiometricLog.attempted_at)
    )
    bio_logs = bio_result.scalars().all()

    audit_result = await db.execute(
        select(AuditLog).where(AuditLog.transaction_id == txn.id).order_by(AuditLog.created_at)
    )
    audit_logs = audit_result.scalars().all()

    fraud_result = await db.execute(select(FraudCase).where(FraudCase.transaction_id == txn.id))
    fraud_case = fraud_result.scalar_one_or_none()

    timeline = []

    timeline.append({
        "step": len(timeline) + 1,
        "event": "Transaction Initiated",
        "status": "completed",
        "timestamp": str(txn.initiated_at) if txn.initiated_at else None,
        "details": f"₹{float(txn.amount):,.0f} to {txn.receiver_name}",
    })

    if txn.risk_details:
        rd = txn.risk_details
        timeline.append({
            "step": len(timeline) + 1,
            "event": "Risk Analysis Complete",
            "status": "completed",
            "timestamp": str(rd.created_at) if rd.created_at else None,
            "details": f"Final score: {rd.core_fusion_score:.2%} | XGBoost: {rd.xgboost_score:.2%} | AutoEncoder: {rd.autoencoder_score:.2%} | Graph: {rd.graph_ai_score:.2%}",
        })

    for otp in otp_records:
        event_name = "OTP Generated (Email)" if otp.email_token else "OTP Generated"
        timeline.append({
            "step": len(timeline) + 1,
            "event": event_name,
            "status": "completed" if otp.email_sent_at else "pending",
            "timestamp": str(otp.generated_at) if otp.generated_at else None,
            "details": f"Sent to: {otp.sent_to} | Expires: {otp.expires_at}",
        })
        if otp.email_clicked_at:
            timeline.append({
                "step": len(timeline) + 1,
                "event": "Email Verification Link Clicked",
                "status": "completed",
                "timestamp": str(otp.email_clicked_at),
                "details": "Customer clicked the verification link",
            })
        if otp.is_verified:
            timeline.append({
                "step": len(timeline) + 1,
                "event": "OTP Verified",
                "status": "completed",
                "timestamp": str(otp.verified_at) if otp.verified_at else None,
                "details": f"Attempts: {otp.attempt_count}",
            })
        elif otp.is_expired:
            timeline.append({
                "step": len(timeline) + 1,
                "event": "OTP Expired",
                "status": "failed",
                "timestamp": str(otp.expires_at) if otp.expires_at else None,
                "details": otp.failure_reason or "OTP expired",
            })

    for bio in bio_logs:
        timeline.append({
            "step": len(timeline) + 1,
            "event": f"Biometric Attempt ({bio.biometric_type})",
            "status": "completed" if bio.result == "SUCCESS" else "failed",
            "timestamp": str(bio.attempted_at) if bio.attempted_at else None,
            "details": f"Result: {bio.result} | Confidence: {bio.confidence_score:.2%}",
        })

    if fraud_case:
        timeline.append({
            "step": len(timeline) + 1,
            "event": "Fraud Case Created",
            "status": "completed",
            "timestamp": str(fraud_case.created_at) if fraud_case.created_at else None,
            "details": f"Case: {fraud_case.case_number} | Severity: {fraud_case.severity}",
        })

    for log in audit_logs:
        timeline.append({
            "step": len(timeline) + 1,
            "event": log.action.replace("_", " ").title(),
            "status": "completed",
            "timestamp": str(log.created_at) if log.created_at else None,
            "details": str(log.details) if log.details else "",
        })

    timeline.sort(key=lambda x: x["timestamp"] or "", reverse=False)

    for i, item in enumerate(timeline):
        item["step"] = i + 1

    return {
        "transaction_id": txn.transaction_id,
        "status": txn.status,
        "decision": txn.decision,
        "timeline": timeline,
    }


@router.get("/model-performance")
async def model_performance(
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)

    result = await db.execute(
        select(TransactionRiskDetail)
        .join(Transaction, Transaction.id == TransactionRiskDetail.transaction_id)
        .where(Transaction.initiated_at >= thirty_days_ago)
    )
    details = result.scalars().all()

    txn_result = await db.execute(
        select(Transaction).where(Transaction.initiated_at >= thirty_days_ago)
    )
    txns = txn_result.scalars().all()

    model_scores: dict[str, list[float]] = {
        "xgboost": [], "autoencoder": [], "graph_ai": [],
        "classical_svm": [], "core_fusion": [], "rule_engine": [],
    }
    latencies: list[float] = []
    total = len(txns)
    fraud_blocked = sum(1 for t in txns if t.status == "FRAUD_BLOCKED")
    false_positive_suspects = sum(1 for t in txns if t.status == "COMPLETED" and t.final_risk_score > 0.7)

    for d in details:
        if d.xgboost_score is not None:
            model_scores["xgboost"].append(float(d.xgboost_score))
        if d.autoencoder_score is not None:
            model_scores["autoencoder"].append(float(d.autoencoder_score))
        if d.graph_ai_score is not None:
            model_scores["graph_ai"].append(float(d.graph_ai_score))
        if d.classical_svm_score is not None:
            model_scores["classical_svm"].append(float(d.classical_svm_score))
        if d.core_fusion_score is not None:
            model_scores["core_fusion"].append(float(d.core_fusion_score))
        if d.rule_engine_score is not None:
            model_scores["rule_engine"].append(float(d.rule_engine_score))

    model_perf = {}
    for model, scores in model_scores.items():
        if scores:
            model_perf[model] = {
                "mean_score": round(sum(scores) / len(scores), 4),
                "min_score": round(min(scores), 4),
                "max_score": round(max(scores), 4),
                "median_score": round(sorted(scores)[len(scores) // 2], 4),
                "std_dev": round((sum((s - sum(scores) / len(scores)) ** 2 for s in scores) / len(scores)) ** 0.5, 4),
                "count": len(scores),
                "above_threshold": sum(1 for s in scores if s > 0.7),
                "detection_rate": round(sum(1 for s in scores if s > 0.7) / max(len(scores), 1) * 100, 2),
            }
        else:
            model_perf[model] = {"mean_score": 0, "count": 0, "detection_rate": 0}

    for txn in txns:
        if txn.processing_time_ms:
            latencies.append(float(txn.processing_time_ms))

    avg_latency = sum(latencies) / max(len(latencies), 1)
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0
    p99_latency = sorted(latencies)[int(len(latencies) * 0.99)] if latencies else 0

    return {
        "period_days": 30,
        "total_transactions": total,
        "fraud_blocked": fraud_blocked,
        "false_positive_suspects": false_positive_suspects,
        "false_positive_rate": round(false_positive_suspects / max(total, 1) * 100, 2),
        "model_performance": model_perf,
        "latency": {
            "avg_ms": round(avg_latency, 2),
            "p95_ms": round(p95_latency, 2),
            "p99_ms": round(p99_latency, 2),
            "max_ms": round(max(latencies), 2) if latencies else 0,
        },
    }


@router.get("/case/{case_id}/timeline")
async def case_investigation_timeline(
    case_id: uuid.UUID,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(FraudCase)
        .where(FraudCase.id == case_id)
        .options(
            selectinload(FraudCase.customer),
            selectinload(FraudCase.feedback),
        )
    )
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    txn_result = await db.execute(
        select(Transaction)
        .where(Transaction.id == case.transaction_id)
        .options(selectinload(Transaction.risk_details))
    )
    txn = txn_result.scalar_one_or_none()

    timeline = []

    timeline.append({
        "step": 1,
        "event": "Transaction Flagged",
        "status": "completed",
        "timestamp": str(txn.initiated_at) if txn and txn.initiated_at else str(case.created_at),
        "details": f"₹{float(case.amount_at_risk):,.0f} flagged as {case.severity}",
    })

    if txn and txn.risk_details:
        rd = txn.risk_details
        timeline.append({
            "step": 2,
            "event": "AI Analysis Complete",
            "status": "completed",
            "timestamp": str(rd.created_at) if rd.created_at else None,
            "details": f"Fraud probability: {rd.core_fusion_score:.1%}",
        })

    timeline.append({
        "step": len(timeline) + 1,
        "event": "Case Opened",
        "status": "completed",
        "timestamp": str(case.created_at) if case.created_at else None,
        "details": f"Case {case.case_number} | Type: {case.case_type}",
    })

    if case.assigned_to:
        timeline.append({
            "step": len(timeline) + 1,
            "event": "Assigned to Analyst",
            "status": "completed",
            "timestamp": str(case.updated_at) if case.updated_at else None,
            "details": f"Assigned to: {case.assigned_to}",
        })

    for fb in (case.feedback or []):
        timeline.append({
            "step": len(timeline) + 1,
            "event": f"Analyst Feedback: {fb.label}",
            "status": "completed",
            "timestamp": str(fb.created_at) if fb.created_at else None,
            "details": fb.notes or "",
        })

    if case.status == "RESOLVED":
        timeline.append({
            "step": len(timeline) + 1,
            "event": "Case Resolved",
            "status": "completed",
            "timestamp": str(case.resolved_at) if case.resolved_at else None,
            "details": case.resolution or "Resolved",
        })

    return {
        "case_number": case.case_number,
        "status": case.status,
        "severity": case.severity,
        "timeline": timeline,
    }
