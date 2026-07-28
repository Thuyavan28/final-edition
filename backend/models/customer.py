from __future__ import annotations

import uuid

from sqlalchemy import Boolean, DateTime, String, Text, Uuid, func, literal_column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    profile_photo_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    date_of_birth: Mapped[str | None] = mapped_column(String(10), nullable=True)
    gender: Mapped[str | None] = mapped_column(String(10), nullable=True)
    address_line1: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address_line2: Mapped[str | None] = mapped_column(String(255), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pincode: Mapped[str | None] = mapped_column(String(10), nullable=True)
    country: Mapped[str] = mapped_column(String(50), server_default="India")
    aadhar_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pan_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("1"))
    kyc_status: Mapped[str] = mapped_column(String(20), server_default="PENDING")

    accounts = relationship("Account", back_populates="customer", lazy="selectin")
    devices = relationship("Device", back_populates="customer", lazy="selectin")
    notifications = relationship("Notification", back_populates="customer", lazy="selectin")
    fraud_cases = relationship("FraudCase", back_populates="customer", lazy="selectin")
    trusted_devices = relationship("TrustedDevice", lazy="selectin")
    trusted_locations = relationship("TrustedLocation", lazy="selectin")
