from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

OTPStatus = Literal["NOT_REQUIRED", "PENDING", "VERIFIED", "FAILED", "TIMEOUT"]
BiometricStatus = Literal["NOT_REQUIRED", "PENDING", "VERIFIED", "FAILED"]
ConfirmationStatus = Literal["NOT_REQUESTED", "PENDING", "CONFIRMED", "DENIED", "NO_RESPONSE"]


class TransactionInput(BaseModel):
    transaction_id: str | None = None
    user_id: str = "USR-LIVE"
    device_id: str = "DEV-LIVE"
    merchant_id: str = "MER-LIVE"
    transaction_type: str = "UPI"
    merchant_category: str = "Retail"
    home_city: str = "Chennai"
    transaction_city: str = "Chennai"

    amount: float = Field(ge=1, le=10_000_000)
    avg_daily_spend: float | None = Field(default=None, ge=100, le=10_000_000)
    hour: int = Field(default=12, ge=0, le=23)
    trusted_device: bool = True
    new_device: int | None = Field(default=None, ge=0, le=1)
    device_trust_score: float | None = Field(default=None, ge=0, le=1)
    distance_km: float = Field(default=0, ge=0, le=25_000)
    travel_time_hours: float = Field(default=24, ge=0, le=500)
    transactions_10min: int = Field(default=1, ge=0, le=500)
    transactions_1h: int = Field(default=2, ge=0, le=1000)
    merchant_risk: float = Field(default=0.2, ge=0, le=1)
    failed_attempts: int = Field(default=0, ge=0, le=30)
    pin_attempts: int = Field(default=1, ge=1, le=30)
    account_age_days: int = Field(default=365, ge=0, le=20_000)
    session_risk: float = Field(default=0.1, ge=0, le=1)
    ip_risk: float = Field(default=0.1, ge=0, le=1)

    age_group: Literal["18-25", "26-35", "36-50", "51+"] = "26-35"
    income_bracket: Literal["LOW", "MIDDLE", "UPPER_MIDDLE", "HIGH"] = "MIDDLE"
    account_type: Literal["SAVINGS", "SALARY", "CURRENT"] = "SAVINGS"
    browser_fingerprint: str = "browser-demo"
    operating_system: str = "Windows"
    timezone: str = "Asia/Kolkata"
    screen_resolution: str = "1920x1080"

    otp_status: OTPStatus = "NOT_REQUIRED"
    biometric_status: BiometricStatus = "NOT_REQUIRED"
    customer_confirmation: ConfirmationStatus = "NOT_REQUESTED"

    @model_validator(mode="after")
    def derive_fields(self) -> "TransactionInput":
        if self.new_device is None:
            self.new_device = 0 if self.trusted_device else 1
        if self.device_trust_score is None:
            self.device_trust_score = 0.9 if self.trusted_device else 0.2
        self.pin_attempts = max(self.pin_attempts, self.failed_attempts + 1)
        return self


class CaseUpdate(BaseModel):
    investigator: str | None = None
    status: Literal["OPEN", "INVESTIGATING", "RESOLVED", "CLOSED"] | None = None
    note: str | None = Field(default=None, max_length=2000)
    analyst_label: Literal["TRUE_POSITIVE", "FALSE_POSITIVE", "UNRESOLVED"] | None = None


class FeedbackInput(BaseModel):
    transaction_id: str
    label: Literal["TRUE_POSITIVE", "FALSE_POSITIVE"]
    analyst: str = "Hackathon Judge"
    notes: str = Field(default="", max_length=2000)
