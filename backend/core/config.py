from __future__ import annotations

import os
from pathlib import Path


_backend_dir = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"sqlite+aiosqlite:///{_backend_dir / 'quantum_bank.db'}",
)

RAW_DATABASE_URL = DATABASE_URL

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "qb-super-secret-key-2025-quantum-bank-hackathon-minimum-32-chars")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
CUSTOMER_TOKEN_EXPIRE_HOURS = int(os.getenv("CUSTOMER_TOKEN_EXPIRE_HOURS", "24"))
ADMIN_TOKEN_EXPIRE_HOURS = int(os.getenv("ADMIN_TOKEN_EXPIRE_HOURS", "8"))

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "mistralai/mistral-7b-instruct")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

OTP_EXPIRE_SECONDS = int(os.getenv("OTP_EXPIRE_SECONDS", "300"))
OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "3"))

OTP_EMAIL_TOKEN_SECRET = os.getenv("OTP_EMAIL_TOKEN_SECRET", "qb-email-otp-secret-key-2025-hackathon-minimum-32-characters")
OTP_EMAIL_TOKEN_EXPIRE_MINUTES = int(os.getenv("OTP_EMAIL_TOKEN_EXPIRE_MINUTES", "15"))

SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@quantumbank.com")
FROM_NAME = os.getenv("FROM_NAME", "Quantum Bank")

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "trained_models"
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173,http://localhost:5174,http://127.0.0.1:5173,http://127.0.0.1:5174")
CUSTOMER_APP_URL = os.getenv("CUSTOMER_APP_URL", "http://localhost:5173")
