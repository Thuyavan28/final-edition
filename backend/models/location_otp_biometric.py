from __future__ import annotations

import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid, func, literal_column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class TransactionLocation(Base):
    __tablename__ = "transaction_locations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    country: Mapped[str] = mapped_column(String(50), server_default="India")
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, server_default="0")
    longitude: Mapped[float] = mapped_column(Float, server_default="0")
    isp: Mapped[str | None] = mapped_column(String(100), nullable=True)
    ip_risk_score: Mapped[float] = mapped_column(Float, server_default="0.1")
    is_vpn: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    is_tor: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    is_trusted_location: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    distance_from_home_km: Mapped[float] = mapped_column(Float, server_default="0")
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())

    transaction = relationship("Transaction", back_populates="locations")


class OTPRecord(Base):
    __tablename__ = "otp_records"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False)
    otp_code: Mapped[str] = mapped_column(String(255), nullable=False)
    otp_type: Mapped[str] = mapped_column(String(20), server_default="TRANSACTION")
    sent_to: Mapped[str] = mapped_column(String(50), nullable=False)
    generated_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=False)
    verified_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    is_expired: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    attempt_count: Mapped[int] = mapped_column(Integer, server_default="0")
    max_attempts: Mapped[int] = mapped_column(Integer, server_default="3")
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    email_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    email_sent_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    email_clicked_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    email_token_used: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))

    transaction = relationship("Transaction", back_populates="otp_records")


class BiometricLog(Base):
    __tablename__ = "biometric_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False)
    biometric_type: Mapped[str] = mapped_column(String(30), nullable=False)
    result: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, server_default="0")
    attempt_number: Mapped[int] = mapped_column(Integer, server_default="1")
    attempted_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    device_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    transaction = relationship("Transaction", back_populates="biometric_logs")


class TrustedDevice(Base):
    __tablename__ = "trusted_devices"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False, index=True)
    device_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("devices.id"), nullable=False)
    added_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)

    device = relationship("Device", back_populates="trusted_links")


class TrustedLocation(Base):
    __tablename__ = "trusted_locations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False, index=True)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    added_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
