from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]
MODEL_DIR = ROOT_DIR / "trained_models"
DATA_DIR = ROOT_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
RUNTIME_DIR = ROOT_DIR / "runtime"
SCORED_DATA_PATH = PROCESSED_DIR / "scored_transactions.csv"
TEST_CASES_PATH = DATA_DIR / "test_cases" / "business_test_cases.json"
DATABASE_PATH = RUNTIME_DIR / "quantum_bank.db"
FRONTEND_ORIGINS = [
    value.strip()
    for value in os.getenv("FRONTEND_ORIGIN", "http://localhost:5173,http://127.0.0.1:5173").split(",")
    if value.strip()
]
API_KEY = os.getenv("QBANK_API_KEY", "")
