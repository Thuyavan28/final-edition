from __future__ import annotations

import uuid

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, Numeric, String, Uuid, func, literal_column
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False, index=True)
    account_number: Mapped[str] = mapped_column(String(20), unique=True, nullable=False, index=True)
    ifsc_code: Mapped[str] = mapped_column(String(20), nullable=False)
    account_type: Mapped[str] = mapped_column(String(20), server_default="SAVINGS")
    balance: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    available_balance: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    total_credited: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    total_debited: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    avg_daily_spend: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    avg_monthly_spend: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    today_spend: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    monthly_spend: Mapped[float] = mapped_column(Numeric(15, 2), server_default="0")
    transaction_limit: Mapped[float] = mapped_column(Numeric(15, 2), server_default="500000")
    upi_id: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    pin_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    pin_attempts: Mapped[int] = mapped_column(Integer, server_default="0")
    is_frozen: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("0"))
    freeze_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
    frozen_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    credit_score: Mapped[int] = mapped_column(Integer, server_default="750")
    risk_profile: Mapped[str] = mapped_column(String(20), server_default="LOW")
    account_age_days: Mapped[int] = mapped_column(Integer, server_default="365")
    is_active: Mapped[bool] = mapped_column(Boolean, server_default=literal_column("1"))
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())

    customer = relationship("Customer", back_populates="accounts")
    sent_transactions = relationship("Transaction", foreign_keys="Transaction.sender_account_id", back_populates="sender_account", lazy="selectin")
    received_transactions = relationship("Transaction", foreign_keys="Transaction.receiver_account_id", back_populates="receiver_account", lazy="selectin")
