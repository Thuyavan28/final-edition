from __future__ import annotations

import random
import string
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import ADMIN_TOKEN_EXPIRE_HOURS, CUSTOMER_TOKEN_EXPIRE_HOURS
from backend.core.security import (
    check_rate_limit,
    clear_login_attempts,
    create_access_token,
    hash_password,
    record_failed_login,
    verify_password,
)
from backend.database import get_db
from backend.models.account import Account
from backend.models.customer import Customer
from backend.models.admin import AdminUser

router = APIRouter(prefix="/api/auth", tags=["auth"])


def generate_account_number() -> str:
    return "QB" + "".join(random.choices(string.digits, k=12))


def generate_upi_id(name: str) -> str:
    clean = name.lower().replace(" ", "").replace(".", "")
    return f"{clean}@quantumbank"


class CustomerRegisterRequest(BaseModel):
    full_name: str
    email: EmailStr
    phone: str
    password: str
    city: str = "Chennai"


class CustomerLoginRequest(BaseModel):
    email: EmailStr
    password: str


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/customer/register")
async def register_customer(req: CustomerRegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Customer).where((Customer.email == req.email) | (Customer.phone == req.phone)))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email or phone already registered")

    customer = Customer(
        full_name=req.full_name,
        email=req.email,
        phone=req.phone,
        password_hash=hash_password(req.password),
        city=req.city,
        kyc_status="VERIFIED",
        is_active=True,
    )
    db.add(customer)
    await db.flush()

    ifsc = "QBKR" + "".join(random.choices(string.digits, k=8))
    account = Account(
        customer_id=customer.id,
        account_number=generate_account_number(),
        ifsc_code=ifsc,
        account_type="SAVINGS",
        balance=100000.0,
        available_balance=100000.0,
        total_credited=100000.0,
        avg_daily_spend=1200.0,
        avg_monthly_spend=35000.0,
        transaction_limit=500000.0,
        upi_id=generate_upi_id(req.full_name),
        pin_hash=hash_password("123456"),
        pin_attempts=0,
        credit_score=750,
        risk_profile="LOW",
        account_age_days=365,
        is_active=True,
    )
    db.add(account)
    await db.commit()

    token = create_access_token({"sub": str(customer.id), "role": "customer"}, CUSTOMER_TOKEN_EXPIRE_HOURS)
    return {
        "access_token": token,
        "token_type": "bearer",
        "customer": {
            "id": str(customer.id),
            "full_name": customer.full_name,
            "email": customer.email,
            "phone": customer.phone,
            "city": customer.city,
        },
    }


@router.post("/customer/login")
async def login_customer(req: CustomerLoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(ip)

    result = await db.execute(select(Customer).where(Customer.email == req.email))
    customer = result.scalar_one_or_none()
    if not customer or not verify_password(req.password, customer.password_hash):
        record_failed_login(ip)
        raise HTTPException(status_code=401, detail="Invalid email or password")

    clear_login_attempts(ip)
    token = create_access_token({"sub": str(customer.id), "role": "customer"}, CUSTOMER_TOKEN_EXPIRE_HOURS)
    return {
        "access_token": token,
        "token_type": "bearer",
        "customer": {
            "id": str(customer.id),
            "full_name": customer.full_name,
            "email": customer.email,
        },
    }


@router.post("/admin/login")
async def login_admin(req: AdminLoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(ip)

    result = await db.execute(select(AdminUser).where(AdminUser.email == req.email))
    admin = result.scalar_one_or_none()
    if not admin or not verify_password(req.password, admin.password_hash):
        record_failed_login(ip)
        raise HTTPException(status_code=401, detail="Invalid email or password")

    clear_login_attempts(ip)
    admin.last_login = datetime.now(timezone.utc)
    await db.commit()

    token = create_access_token({"sub": str(admin.id), "role": "admin"}, ADMIN_TOKEN_EXPIRE_HOURS)
    return {
        "access_token": token,
        "token_type": "bearer",
        "admin": {
            "id": str(admin.id),
            "full_name": admin.full_name,
            "email": admin.email,
            "role": admin.role,
        },
    }
