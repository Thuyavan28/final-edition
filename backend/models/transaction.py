from __future__ import annotations

import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    sender_account_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("accounts.id"), nullable=False, index=True)
    receiver_account_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), ForeignKey("accounts.id"), nullable=True)
    sender_upi_id: Mapped[str] = mapped_column(String(50), nullable=False)
    receiver_upi_id: Mapped[str] = mapped_column(String(50), nullable=False)
    receiver_name: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), server_default="INR")
    transaction_type: Mapped[str] = mapped_column(String(30), server_default="UPI_TRANSFER")
    merchant_name: Mapped[str] = mapped_column(String(255), server_default="Unknown")
    merchant_category: Mapped[str] = mapped_column(String(100), server_default="General")
    merchant_risk_score: Mapped[float] = mapped_column(Float, server_default="0.2")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(30), server_default="INITIATED", index=True)
    risk_tier: Mapped[str] = mapped_column(String(20), server_default="LOW")
    final_risk_score: Mapped[float] = mapped_column(Float, server_default="0")
    fraud_category: Mapped[str | None] = mapped_column(String(50), nullable=True)
    decision: Mapped[str] = mapped_column(String(30), server_default="PENDING")
    initiated_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    processing_time_ms: Mapped[float] = mapped_column(Float, server_default="0")

    sender_account = relationship("Account", foreign_keys=[sender_account_id], back_populates="sent_transactions")
    receiver_account = relationship("Account", foreign_keys=[receiver_account_id], back_populates="received_transactions")
    risk_details = relationship("TransactionRiskDetail", back_populates="transaction", uselist=False, lazy="selectin")
    locations = relationship("TransactionLocation", back_populates="transaction", lazy="selectin")
    otp_records = relationship("OTPRecord", back_populates="transaction", lazy="selectin")
    biometric_logs = relationship("BiometricLog", back_populates="transaction", lazy="selectin")
    fraud_case = relationship("FraudCase", back_populates="transaction", uselist=False, lazy="selectin")
