from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.fraud_case import Notification


async def create_notification(
    db: AsyncSession,
    customer_id: uuid.UUID,
    title: str,
    message: str,
    notification_type: str = "INFO",
    transaction_id: uuid.UUID | None = None,
) -> Notification:
    notif = Notification(
        customer_id=customer_id,
        transaction_id=transaction_id,
        type=notification_type,
        channel="IN_APP",
        title=title,
        message=message,
    )
    db.add(notif)
    await db.flush()
    return notif


async def get_customer_notifications(
    db: AsyncSession,
    customer_id: uuid.UUID,
    limit: int = 50,
) -> list[Notification]:
    from sqlalchemy import select
    result = await db.execute(
        select(Notification)
        .where(Notification.customer_id == customer_id)
        .order_by(Notification.sent_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def mark_notification_read(
    db: AsyncSession,
    notification_id: uuid.UUID,
) -> bool:
    from sqlalchemy import select
    from datetime import datetime, timezone
    result = await db.execute(select(Notification).where(Notification.id == notification_id))
    notif = result.scalar_one_or_none()
    if not notif:
        return False
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    await db.flush()
    return True
