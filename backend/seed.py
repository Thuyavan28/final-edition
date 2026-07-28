from __future__ import annotations

import asyncio
import random
import sys
import string
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.core.security import hash_password
from backend.database import AsyncSessionLocal
import backend.models  # noqa: F401 – registers all models with the Base registry
from backend.models.customer import Customer
from backend.models.account import Account
from backend.models.fraud_case import AdminUser, Notification

DEMO_CUSTOMERS = [
    {
        "full_name": "Arjun Sharma",
        "email": "arjun@quantumbank.com",
        "phone": "+919876543210",
        "password": "password123",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "account_number": "QB000000000001",
        "upi_id": "arjun@quantumbank",
        "balance": 500000,
        "avg_daily_spend": 1200,
        "credit_score": 780,
        "risk_profile": "LOW",
        "account_age_days": 820,
    },
    {
        "full_name": "Rajan Kumar",
        "email": "rajan@quantumbank.com",
        "phone": "+919876543211",
        "password": "password123",
        "city": "Mumbai",
        "state": "Maharashtra",
        "account_number": "QB000000000002",
        "upi_id": "rajan@quantumbank",
        "balance": 350000,
        "avg_daily_spend": 3000,
        "credit_score": 720,
        "risk_profile": "MEDIUM",
        "account_age_days": 450,
    },
    {
        "full_name": "Vikram Singh",
        "email": "vikram@quantumbank.com",
        "phone": "+919876543212",
        "password": "password123",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "account_number": "QB000000000003",
        "upi_id": "vikram@quantumbank",
        "balance": 250000,
        "avg_daily_spend": 1500,
        "credit_score": 650,
        "risk_profile": "HIGH",
        "account_age_days": 200,
    },
    {
        "full_name": "Priya Patel",
        "email": "priya@quantumbank.com",
        "phone": "+919876543213",
        "password": "password123",
        "city": "Delhi",
        "state": "Delhi",
        "account_number": "QB000000000004",
        "upi_id": "priya@quantumbank",
        "balance": 800000,
        "avg_daily_spend": 5000,
        "credit_score": 810,
        "risk_profile": "LOW",
        "account_age_days": 1200,
    },
]

DEMO_ADMIN = {
    "full_name": "Admin Officer",
    "email": "admin@quantumbank.com",
    "password": "admin123",
    "role": "SUPER_ADMIN",
    "branch": "Chennai HQ",
    "employee_id": "QB-EMP-001",
}


async def seed():
    from sqlalchemy import select

    import backend.models  # noqa: F401 – registers all models with the Base registry
    from backend.database import engine
    from backend.models.base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables ensured.")

    async with AsyncSessionLocal() as db:

        existing = await db.execute(select(Customer).limit(1))
        if existing.scalar_one_or_none():
            print("Database already seeded. Skipping.")
            return

        print("Seeding database...")

        for cust_data in DEMO_CUSTOMERS:
            customer = Customer(
                full_name=cust_data["full_name"],
                email=cust_data["email"],
                phone=cust_data["phone"],
                password_hash=hash_password(cust_data["password"]),
                city=cust_data["city"],
                state=cust_data["state"],
                kyc_status="VERIFIED",
                is_active=True,
            )
            db.add(customer)
            await db.flush()

            ifsc = "QBKR" + "".join(random.choices(string.digits, k=8))
            account = Account(
                customer_id=customer.id,
                account_number=cust_data["account_number"],
                ifsc_code=ifsc,
                account_type="SAVINGS",
                balance=cust_data["balance"],
                available_balance=cust_data["balance"],
                total_credited=cust_data["balance"],
                avg_daily_spend=cust_data["avg_daily_spend"],
                avg_monthly_spend=cust_data["avg_daily_spend"] * 30,
                transaction_limit=500000,
                upi_id=cust_data["upi_id"],
                pin_hash=hash_password("123456"),
                pin_attempts=0,
                credit_score=cust_data["credit_score"],
                risk_profile=cust_data["risk_profile"],
                account_age_days=cust_data["account_age_days"],
                is_active=True,
            )
            db.add(account)

            notif = Notification(
                customer_id=customer.id,
                type="WELCOME",
                title="Welcome to Quantum Bank",
                message=f"Welcome {cust_data['full_name']}! Your account is ready. UPI ID: {cust_data['upi_id']}",
            )
            db.add(notif)

        admin = AdminUser(
            full_name=DEMO_ADMIN["full_name"],
            email=DEMO_ADMIN["email"],
            password_hash=hash_password(DEMO_ADMIN["password"]),
            role=DEMO_ADMIN["role"],
            branch=DEMO_ADMIN["branch"],
            employee_id=DEMO_ADMIN["employee_id"],
            is_active=True,
        )
        db.add(admin)

        await db.commit()
        print("Database seeded successfully!")
        print(f"  Customers: {len(DEMO_CUSTOMERS)}")
        print(f"  Admin: {DEMO_ADMIN['email']} / {DEMO_ADMIN['password']}")
        print(f"  Customer login: any email above / password123")
        print(f"  UPI PIN: 123456")


if __name__ == "__main__":
    asyncio.run(seed())
