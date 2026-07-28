from __future__ import annotations

import uuid

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    admin_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), ForeignKey("admin_users.id"), nullable=True)
    customer_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=True)
    transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
