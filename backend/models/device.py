from __future__ import annotations

import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Uuid, func, literal_column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False, index=True)
    device_fingerprint: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    device_name: Mapped[str] = mapped_column(String(255), server_default="Unknown Device")
    device_type: Mapped[str] = mapped_column(String(50), server_default="unknown")
    os_name: Mapped[str] = mapped_column(String(50), server_default="Unknown")
    os_version: Mapped[str] = mapped_column(String(50), server_default="Unknown")
    browser: Mapped[str] = mapped_column(String(100), server_default="Unknown")
    screen_resolution: Mapped[str | None] = mapped_column(String(20), nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    is_trusted: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    trust_score: Mapped[float] = mapped_column(Float, server_default="0.3")
    first_seen: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    total_transactions: Mapped[int] = mapped_column(Integer, server_default="0")
    fraud_count: Mapped[int] = mapped_column(Integer, server_default="0")
    is_blacklisted: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))

    customer = relationship("Customer", back_populates="devices")
    trusted_links = relationship("TrustedDevice", back_populates="device", lazy="selectin")
