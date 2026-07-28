from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import get_current_customer
from backend.database import get_db
from backend.models.account import Account
from backend.models.customer import Customer
from backend.models.device import Device
from backend.models.fraud_case import FraudCase, Notification
from backend.models.transaction import Transaction
from backend.services.notification_service import get_customer_notifications, mark_notification_read

router = APIRouter(prefix="/api/customer", tags=["customer"])


class SupportRequest(BaseModel):
    subject: str
    message: str
    priority: str = "HIGH"


@router.get("/profile")
async def get_profile(customer: Customer = Depends(get_current_customer)):
    return {
        "id": str(customer.id),
        "full_name": customer.full_name,
        "email": customer.email,
        "phone": customer.phone,
        "city": customer.city,
        "state": customer.state,
        "address_line1": customer.address_line1,
        "pincode": customer.pincode,
        "country": customer.country,
        "date_of_birth": customer.date_of_birth,
        "gender": customer.gender,
        "kyc_status": customer.kyc_status,
        "created_at": str(customer.created_at) if customer.created_at else None,
    }


@router.get("/account")
async def get_account(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.customer_id == customer.id, Account.is_active == True))
    account = result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="No active account found")
    return {
        "id": str(account.id),
        "account_number": account.account_number,
        "ifsc_code": account.ifsc_code,
        "account_type": account.account_type,
        "balance": float(account.balance),
        "available_balance": float(account.available_balance),
        "total_credited": float(account.total_credited),
        "total_debited": float(account.total_debited),
        "avg_daily_spend": float(account.avg_daily_spend),
        "avg_monthly_spend": float(account.avg_monthly_spend),
        "today_spend": float(account.today_spend),
        "monthly_spend": float(account.monthly_spend),
        "transaction_limit": float(account.transaction_limit),
        "upi_id": account.upi_id,
        "is_frozen": account.is_frozen,
        "freeze_reason": account.freeze_reason,
        "credit_score": account.credit_score,
        "risk_profile": account.risk_profile,
        "account_age_days": account.account_age_days,
        "created_at": str(account.created_at) if account.created_at else None,
    }


@router.get("/transactions")
async def get_transactions(
    limit: int = 20,
    offset: int = 0,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.customer_id == customer.id))
    account = result.scalar_one_or_none()
    if not account:
        return {"transactions": []}

    tx_result = await db.execute(
        select(Transaction)
        .where(
            (Transaction.sender_account_id == account.id) | (Transaction.receiver_account_id == account.id)
        )
        .order_by(Transaction.initiated_at.desc())
        .offset(offset)
        .limit(limit)
    )
    transactions = tx_result.scalars().all()

    total_result = await db.execute(
        select(func.count(Transaction.id))
        .where(
            (Transaction.sender_account_id == account.id) | (Transaction.receiver_account_id == account.id)
        )
    )
    total_count = total_result.scalar() or 0

    return {
        "total": total_count,
        "transactions": [
            {
                "id": str(tx.id),
                "transaction_id": tx.transaction_id,
                "amount": float(tx.amount),
                "currency": tx.currency,
                "transaction_type": tx.transaction_type,
                "merchant_name": tx.merchant_name,
                "merchant_category": tx.merchant_category,
                "receiver_name": tx.receiver_name,
                "receiver_upi_id": tx.receiver_upi_id,
                "status": tx.status,
                "risk_tier": tx.risk_tier,
                "decision": tx.decision,
                "initiated_at": str(tx.initiated_at) if tx.initiated_at else None,
                "completed_at": str(tx.completed_at) if tx.completed_at else None,
                "is_sender": str(tx.sender_account_id) == str(account.id),
            }
            for tx in transactions
        ]
    }


@router.get("/notifications")
async def get_notifications(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    notifs = await get_customer_notifications(db, customer.id)
    return {
        "notifications": [
            {
                "id": str(n.id),
                "type": n.type,
                "title": n.title,
                "message": n.message,
                "is_read": n.is_read,
                "sent_at": str(n.sent_at) if n.sent_at else None,
            }
            for n in notifs
        ]
    }


@router.patch("/notifications/{notification_id}/read")
async def read_notification(
    notification_id: uuid.UUID,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    success = await mark_notification_read(db, notification_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True}


@router.get("/devices")
async def get_devices(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Device).where(Device.customer_id == customer.id))
    devices = result.scalars().all()
    return {
        "devices": [
            {
                "id": str(d.id),
                "device_fingerprint": d.device_fingerprint,
                "device_name": d.device_name,
                "device_type": d.device_type,
                "os_name": d.os_name,
                "is_trusted": d.is_trusted,
                "trust_score": d.trust_score,
                "last_seen": str(d.last_seen) if d.last_seen else None,
            }
            for d in devices
        ]
    }


@router.delete("/devices/{device_id}")
async def remove_device(
    device_id: uuid.UUID,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Device).where(Device.id == device_id, Device.customer_id == customer.id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    await db.delete(device)
    await db.commit()
    return {"success": True}


@router.get("/freeze-status")
async def get_freeze_status(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Account).where(Account.customer_id == customer.id, Account.is_active == True))
    account = result.scalar_one_or_none()
    if not account:
        return {"is_frozen": False}
    return {
        "is_frozen": account.is_frozen,
        "freeze_reason": account.freeze_reason,
        "frozen_at": str(account.frozen_at) if account.frozen_at else None,
    }


@router.get("/fraud-cases")
async def get_fraud_cases(
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(FraudCase)
        .where(FraudCase.customer_id == customer.id)
        .order_by(FraudCase.created_at.desc())
        .limit(20)
    )
    cases = result.scalars().all()
    return {
        "cases": [
            {
                "id": str(c.id),
                "case_number": c.case_number,
                "case_type": c.case_type,
                "severity": c.severity,
                "status": c.status,
                "amount_at_risk": float(c.amount_at_risk),
                "created_at": str(c.created_at) if c.created_at else None,
            }
            for c in cases
        ]
    }


@router.post("/support-request")
async def create_support_request(
    req: SupportRequest,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    from backend.services.notification_service import create_notification
    await create_notification(
        db, customer.id,
        "Support Request",
        f"[{req.priority}] {req.subject}: {req.message}",
        "SUPPORT",
    )
    return {"success": True, "message": "Support request submitted. We'll contact you shortly."}
