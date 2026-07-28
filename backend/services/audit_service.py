from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.audit_log import AuditLog


async def log_action(
    db: AsyncSession,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    admin_id: uuid.UUID | None = None,
    customer_id: uuid.UUID | None = None,
    transaction_id: uuid.UUID | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    entry = AuditLog(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        admin_id=admin_id,
        customer_id=customer_id,
        transaction_id=transaction_id,
        ip_address=ip_address,
        details=details,
    )
    db.add(entry)
    await db.flush()
    return entry


async def log_admin_action(
    db: AsyncSession,
    admin_id: uuid.UUID,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    ip_address: str | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    return await log_action(
        db, action=action, entity_type=entity_type, entity_id=entity_id,
        admin_id=admin_id, ip_address=ip_address, details=details,
    )


async def log_otp_event(
    db: AsyncSession,
    action: str,
    transaction_id: uuid.UUID,
    customer_id: uuid.UUID,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    return await log_action(
        db, action=action, entity_type="OTP",
        transaction_id=transaction_id, customer_id=customer_id,
        details=details,
    )


async def log_biometric_event(
    db: AsyncSession,
    action: str,
    transaction_id: uuid.UUID,
    customer_id: uuid.UUID,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    return await log_action(
        db, action=action, entity_type="BIOMETRIC",
        transaction_id=transaction_id, customer_id=customer_id,
        details=details,
    )


async def log_model_prediction(
    db: AsyncSession,
    transaction_id: uuid.UUID,
    customer_id: uuid.UUID,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    return await log_action(
        db, action="MODEL_PREDICTION", entity_type="TRANSACTION",
        transaction_id=transaction_id, customer_id=customer_id,
        details=details,
    )
