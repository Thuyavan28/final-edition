from __future__ import annotations

import uuid

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base


class TransactionRiskDetail(Base):
    __tablename__ = "transaction_risk_details"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(), primary_key=True, default=uuid.uuid4)
    transaction_id: Mapped[uuid.UUID] = mapped_column(Uuid(), ForeignKey("transactions.id"), unique=True, nullable=False, index=True)
    rule_engine_score: Mapped[float] = mapped_column(Float, server_default="0")
    xgboost_score: Mapped[float] = mapped_column(Float, server_default="0")
    autoencoder_score: Mapped[float] = mapped_column(Float, server_default="0")
    graph_ai_score: Mapped[float] = mapped_column(Float, server_default="0")
    classical_svm_score: Mapped[float] = mapped_column(Float, server_default="0")
    quantum_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    quantum_invoked: Mapped[bool] = mapped_column(default=False)
    quantum_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    core_fusion_score: Mapped[float] = mapped_column(Float, server_default="0")
    amount_ratio: Mapped[float] = mapped_column(Float, server_default="1")
    distance_km: Mapped[float] = mapped_column(Float, server_default="0")
    impossible_travel: Mapped[bool] = mapped_column(default=False)
    night_transaction: Mapped[bool] = mapped_column(default=False)
    velocity_risk: Mapped[float] = mapped_column(Float, server_default="0")
    device_risk: Mapped[float] = mapped_column(Float, server_default="0")
    behavioral_risk: Mapped[float] = mapped_column(Float, server_default="0")
    evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_report: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[func.now()] = mapped_column(DateTime(timezone=True), server_default=func.now())

    transaction = relationship("Transaction", back_populates="risk_details")
