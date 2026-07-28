"""Create missing investigations table and fix schema."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend.database import engine
from sqlalchemy import text


async def migrate():
    async with engine.begin() as conn:
        await conn.execute(text("""
            CREATE TABLE IF NOT EXISTS investigations (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                case_id UUID NOT NULL REFERENCES fraud_cases(id),
                admin_id UUID NOT NULL REFERENCES admin_users(id),
                status VARCHAR(20) DEFAULT 'OPEN',
                findings TEXT,
                evidence_notes TEXT,
                risk_assessment VARCHAR(20) DEFAULT 'MEDIUM',
                recommended_action VARCHAR(50),
                resolution TEXT,
                created_at TIMESTAMPTZ DEFAULT now(),
                updated_at TIMESTAMPTZ DEFAULT now()
            )
        """))
        await conn.execute(text("CREATE INDEX IF NOT EXISTS ix_investigations_case_id ON investigations(case_id)"))
        await conn.execute(text("CREATE INDEX IF NOT EXISTS ix_investigations_status ON investigations(status)"))
        print("investigations table created successfully!")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(migrate())
