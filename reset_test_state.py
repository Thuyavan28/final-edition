"""Reset all accounts to clean state for testing."""
import asyncio
from backend.database import AsyncSessionLocal
from sqlalchemy import text

async def reset_db():
    async with AsyncSessionLocal() as db:
        await db.execute(text("UPDATE accounts SET pin_attempts = 0, is_frozen = false, freeze_reason = NULL, frozen_at = NULL, is_active = true"))
        await db.execute(text("DELETE FROM investigations"))
        await db.execute(text("DELETE FROM analyst_feedback"))
        await db.execute(text("DELETE FROM otp_records"))
        await db.execute(text("DELETE FROM biometric_logs"))
        await db.execute(text("DELETE FROM fraud_cases"))
        await db.execute(text("DELETE FROM notifications"))
        await db.execute(text("DELETE FROM transaction_risk_details"))
        await db.execute(text("DELETE FROM transaction_locations"))
        await db.execute(text("DELETE FROM transactions"))
        await db.execute(text("UPDATE accounts SET balance = 500000, available_balance = 500000, today_spend = 0, monthly_spend = 0"))
        await db.commit()
        print("Database reset complete")

if __name__ == "__main__":
    asyncio.run(reset_db())
