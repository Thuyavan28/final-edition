from __future__ import annotations

import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Numeric, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class FraudCase(Base):
    __tablename__ = "fraud_cases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    case_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=False, index=True)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False)
    case_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), server_default="OPEN", index=True)
    assigned_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    amount_at_risk: Mapped[float] = mapped_column(Numeric(15, 2), nullable=False)
    llm_report: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyst_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    analyst_label: Mapped[str | None] = mapped_column(String(30), nullable=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    resolved_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)

    transaction = relationship("Transaction", back_populates="fraud_case")
    customer = relationship("Customer", back_populates="fraud_cases")
    feedback = relationship("AnalystFeedback", back_populates="case", lazy="selectin")
    investigations = relationship("Investigation", back_populates="case", lazy="noload")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    customer_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("customers.id"), nullable=False, index=True)
    transaction_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(), ForeignKey("transactions.id"), nullable=True)
    type: Mapped[str] = mapped_column(String(30), nullable=False)
    channel: Mapped[str] = mapped_column(String(20), server_default="IN_APP")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(default=False)
    sent_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    read_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)

    customer = relationship("Customer", back_populates="notifications")


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(30), server_default="ANALYST")
    branch: Mapped[str | None] = mapped_column(String(100), nullable=True)
    employee_id: Mapped[str | None] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    last_login: Mapped[func.now()] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AnalystFeedback(Base):
    __tablename__ = "analyst_feedback"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("fraud_cases.id"), nullable=False, index=True)
    analyst_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("admin_users.id"), nullable=False)
    label: Mapped[str] = mapped_column(String(30), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())

    case = relationship("FraudCase", back_populates="feedback")


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    case_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("fraud_cases.id"), nullable=False, index=True)
    admin_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("admin_users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), server_default="OPEN", index=True)
    findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    evidence_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_assessment: Mapped[str] = mapped_column(String(20), server_default="MEDIUM")
    recommended_action: Mapped[str | None] = mapped_column(String(50), nullable=True)
    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    case = relationship("FraudCase", back_populates="investigations")
    admin = relationship("AdminUser")
