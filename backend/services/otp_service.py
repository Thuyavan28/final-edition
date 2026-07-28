from __future__ import annotations

import random
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import OTP_EXPIRE_SECONDS, OTP_MAX_ATTEMPTS
from backend.models.location_otp_biometric import OTPRecord


def generate_otp() -> str:
    return "".join(random.choices(string.digits, k=6))


async def create_otp(
    db: AsyncSession,
    transaction_id,
    customer_id,
    phone: str,
) -> tuple[str, OTPRecord]:
    otp_code = generate_otp()
    now = datetime.now(timezone.utc)
    record = OTPRecord(
        transaction_id=transaction_id,
        customer_id=customer_id,
        otp_code=otp_code,
        otp_type="TRANSACTION",
        sent_to=phone,
        generated_at=now,
        expires_at=now + timedelta(seconds=OTP_EXPIRE_SECONDS),
        attempt_count=0,
        max_attempts=OTP_MAX_ATTEMPTS,
    )
    db.add(record)
    await db.flush()
    return otp_code, record


async def create_otp_with_email(
    db: AsyncSession,
    transaction_id,
    customer_id,
    phone: str,
    email: str,
    customer_name: str,
    amount: float,
    receiver_name: str,
    merchant_name: str,
    device_info: str,
    location_info: str,
) -> tuple[str, OTPRecord, str]:
    otp_code = generate_otp()
    now = datetime.now(timezone.utc)
    record = OTPRecord(
        transaction_id=transaction_id,
        customer_id=customer_id,
        otp_code=otp_code,
        otp_type="TRANSACTION",
        sent_to=phone,
        generated_at=now,
        expires_at=now + timedelta(seconds=OTP_EXPIRE_SECONDS),
        attempt_count=0,
        max_attempts=OTP_MAX_ATTEMPTS,
    )
    db.add(record)
    await db.flush()

    from backend.services.email_service import create_otp_email_token, send_otp_confirmation_email
    email_token = create_otp_email_token(str(record.id), str(transaction_id), str(customer_id))
    record.email_token = email_token
    record.email_sent_at = now
    await db.flush()

    transaction_time = now.strftime("%d %b %Y, %I:%M %p UTC")
    await send_otp_confirmation_email(
        to_email=email,
        customer_name=customer_name,
        amount=amount,
        receiver_name=receiver_name,
        merchant_name=merchant_name,
        device_info=device_info,
        location_info=location_info,
        transaction_time=transaction_time,
        email_token=email_token,
        otp_code=otp_code,
    )

    return otp_code, record, email_token


def _utcnow():
    return datetime.now(timezone.utc)


def _ensure_aware(dt):
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


async def verify_otp(
    db: AsyncSession,
    transaction_id,
    otp_entered: str,
) -> dict[str, any]:
    result = await db.execute(
        select(OTPRecord).where(
            OTPRecord.transaction_id == transaction_id,
            OTPRecord.is_verified == False,
            OTPRecord.is_expired == False,
        ).order_by(OTPRecord.generated_at.desc())
    )
    record = result.scalar_one_or_none()
    if not record:
        return {"success": False, "reason": "NO_OTP_FOUND", "message": "No active OTP found"}

    now = _utcnow()
    if now > _ensure_aware(record.expires_at):
        record.is_expired = True
        return {"success": False, "reason": "EXPIRED_FREEZE", "message": "OTP expired. Account frozen for security."}

    if otp_entered.strip() == record.otp_code.strip():
        record.is_verified = True
        record.verified_at = now
        return {"success": True, "reason": "VERIFIED", "message": "OTP verified successfully"}
    else:
        record.attempt_count += 1
        await db.flush()
        if record.attempt_count >= record.max_attempts:
            return {"success": False, "reason": "ATTEMPTS_EXCEEDED_FREEZE", "message": "Max OTP attempts exceeded. Account frozen."}
        remaining = record.max_attempts - record.attempt_count
        record.failure_reason = f"Wrong OTP entered. {remaining} attempts remaining."
        return {"success": False, "reason": "WRONG_OTP", "message": f"Wrong OTP. {remaining} attempts remaining.", "attempts_remaining": remaining}


async def cancel_otp(
    db: AsyncSession,
    transaction_id,
) -> dict[str, any]:
    """Cancel an active OTP when the frontend countdown reaches zero."""
    result = await db.execute(
        select(OTPRecord).where(
            OTPRecord.transaction_id == transaction_id,
            OTPRecord.is_verified == False,
            OTPRecord.is_expired == False,
        ).order_by(OTPRecord.generated_at.desc())
    )
    record = result.scalar_one_or_none()
    if not record:
        return {"cancelled": False, "reason": "NO_OTP_FOUND"}

    if record.is_verified:
        return {"cancelled": False, "reason": "ALREADY_VERIFIED"}

    now = _utcnow()
    if now > _ensure_aware(record.expires_at):
        record.is_expired = True
        return {"cancelled": True, "reason": "EXPIRED_FREEZE", "message": "OTP expired. Account frozen for security."}

    record.is_expired = True
    record.failure_reason = "OTP cancelled — not entered within the allowed time"
    return {"cancelled": True, "reason": "CANCELLED_FREEZE", "message": "Transaction cancelled — OTP not entered within the allowed time"}
