from __future__ import annotations

import random
import string
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update

from backend.core.security import get_current_customer, verify_password
from backend.core.config import OTP_EXPIRE_SECONDS
from backend.database import get_db
from backend.models.account import Account
from backend.models.customer import Customer
from backend.models.device import Device
from backend.models.location_otp_biometric import TrustedDevice, TrustedLocation
from backend.models.fraud_case import FraudCase
from backend.models.location_otp_biometric import BiometricLog, OTPRecord, TransactionLocation
from backend.models.transaction import Transaction
from backend.models.transaction_risk_detail import TransactionRiskDetail
from backend.services.feature_engineering import build_features, haversine_km
from backend.services.llm_service import generate_llm_report
from backend.services.notification_service import create_notification
from backend.services.otp_service import create_otp, create_otp_with_email, verify_otp, cancel_otp
from backend.services.rule_engine import evaluate_business_rules
from backend.services.scoring_service import scoring_service
from backend.services.websocket_manager import manager
from backend.services.audit_service import log_otp_event, log_model_prediction
from backend.services.email_service import decode_otp_email_token, create_otp_email_token

router = APIRouter(prefix="/api/transaction", tags=["transaction"])


class InitiateRequest(BaseModel):
    sender_upi_id: str
    receiver_upi_id: str
    amount: float
    pin: str
    device_fingerprint: str
    latitude: float = 13.0827
    longitude: float = 80.2707
    ip_address: str = "127.0.0.1"
    hour: int = 12
    merchant_name: str = "Unknown Merchant"
    merchant_category: str = "General"
    merchant_risk_score: float = 0.2
    description: str = ""


class VerifyOTPRequest(BaseModel):
    transaction_id: str
    otp_entered: str
    device_fingerprint: str = ""


class VerifyBiometricRequest(BaseModel):
    transaction_id: str
    biometric_type: str = "fingerprint"
    result: str = "SUCCESS"
    confidence_score: float = 0.95


class CancelOTPRequest(BaseModel):
    transaction_id: str


HOME_LAT = 13.0827
HOME_LON = 80.2707
HOME_CITIES = {"Chennai": (13.0827, 80.2707), "Mumbai": (19.0760, 72.8777), "Delhi": (28.7041, 77.1025), "Bangalore": (12.9716, 77.5946), "Hyderabad": (17.3850, 78.4867)}


def generate_txn_id() -> str:
    return "TXN-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))


def generate_case_number() -> str:
    return "QB-CASE-" + "".join(random.choices(string.digits, k=8))


def get_home_coords(customer_city: str | None) -> tuple[float, float]:
    if customer_city and customer_city in HOME_CITIES:
        return HOME_CITIES[customer_city]
    return HOME_LAT, HOME_LON


@router.post("/initiate")
async def initiate_transaction(req: InitiateRequest, db: AsyncSession = Depends(get_db)):
    from backend.models.customer import Customer as CustModel
    result = await db.execute(
        select(Account)
        .where(Account.upi_id == req.sender_upi_id)
        .options(selectinload(Account.customer).selectinload(CustModel.devices))
        .options(selectinload(Account.customer).selectinload(CustModel.trusted_devices))
        .options(selectinload(Account.customer).selectinload(CustModel.trusted_locations))
    )
    sender = result.scalar_one_or_none()
    if not sender:
        raise HTTPException(status_code=404, detail="Sender account not found")

    if not verify_password(req.pin, sender.pin_hash):
        sender.pin_attempts = (sender.pin_attempts or 0) + 1
        if sender.pin_attempts >= 3:
            sender.is_frozen = True
            sender.freeze_reason = "Multiple wrong PIN attempts"
            sender.frozen_at = datetime.now(timezone.utc)
            await db.commit()
            return {"status": "FROZEN", "message": "Account frozen due to multiple wrong PIN attempts", "freeze_reason": sender.freeze_reason}
        await db.commit()
        raise HTTPException(status_code=400, detail=f"Wrong PIN. {3 - sender.pin_attempts} attempts remaining.")

    sender.pin_attempts = 0

    if sender.is_frozen:
        await db.commit()
        raise HTTPException(status_code=403, detail=f"Account is frozen: {sender.freeze_reason}")

    if float(sender.available_balance) < req.amount:
        await db.commit()
        raise HTTPException(status_code=400, detail="Insufficient balance")

    if req.amount > float(sender.transaction_limit):
        await db.commit()
        raise HTTPException(status_code=400, detail="Transaction limit exceeded")

    customer = sender.customer
    customer_devices = customer.devices if customer else []
    trusted_devices_list = customer.trusted_devices if customer else []
    trusted_locs = customer.trusted_locations if customer else []

    existing_dev = None
    for d in customer_devices:
        if d.device_fingerprint == req.device_fingerprint:
            existing_dev = d
            break

    new_device_flag = False
    device_trust_score = 0.3
    if not existing_dev:
        existing_dev = Device(
            customer_id=sender.customer_id,
            device_fingerprint=req.device_fingerprint,
            device_name="Unknown Device",
            device_type="unknown",
            is_trusted=False,
            trust_score=0.3,
        )
        db.add(existing_dev)
        await db.flush()
        new_device_flag = True
    else:
        existing_dev.last_seen = datetime.now(timezone.utc)
        device_trust_score = existing_dev.trust_score

    td_ids = {td.device_id for td in trusted_devices_list}
    is_trusted_device = existing_dev.id in td_ids

    home_lat, home_lon = get_home_coords(customer.city if customer else "Chennai")
    distance = haversine_km(home_lat, home_lon, req.latitude, req.longitude)

    is_trusted_location = any(haversine_km(tl.latitude, tl.longitude, req.latitude, req.longitude) < 50 for tl in trusted_locs) or distance < 50

    now_utc = datetime.now(timezone.utc)
    t10 = now_utc - timedelta(minutes=10)
    t1h = now_utc - timedelta(hours=1)
    r10 = await db.execute(select(func.count(Transaction.id)).where(Transaction.sender_account_id == sender.id, Transaction.initiated_at >= t10))
    r1h = await db.execute(select(func.count(Transaction.id)).where(Transaction.sender_account_id == sender.id, Transaction.initiated_at >= t1h))
    tx_10min = r10.scalar() or 0
    tx_1h = r1h.scalar() or 0

    from backend.services.feature_engineering import build_features as bf
    features = bf(
        amount=req.amount,
        avg_daily_spend=float(sender.avg_daily_spend),
        hour=req.hour,
        new_device=new_device_flag,
        device_trust_score=device_trust_score,
        distance_km=distance,
        transactions_10min=tx_10min,
        transactions_1h=tx_1h,
        merchant_risk=req.merchant_risk_score,
        failed_attempts=0,
        pin_attempts=sender.pin_attempts,
        account_age_days=sender.account_age_days,
        session_risk=0.1,
        ip_risk=0.1,
        is_vpn=False,
        is_trusted_device=is_trusted_device,
        is_trusted_location=is_trusted_location,
    )
    features["amount"] = req.amount
    features["avg_daily_spend"] = float(sender.avg_daily_spend)

    rule_result = evaluate_business_rules(
        {**features, "is_trusted_device": is_trusted_device, "is_trusted_location": is_trusted_location, "new_device": new_device_flag},
        {"pin_attempts": sender.pin_attempts},
    )

    if rule_result["fast_approve"]:
        txn = Transaction(
            transaction_id=generate_txn_id(),
            sender_account_id=sender.id,
            receiver_account_id=None,
            sender_upi_id=req.sender_upi_id,
            receiver_upi_id=req.receiver_upi_id,
            receiver_name=req.receiver_upi_id.split("@")[0].replace(".", " ").title(),
            amount=req.amount,
            merchant_name=req.merchant_name,
            merchant_category=req.merchant_category,
            merchant_risk_score=req.merchant_risk_score,
            description=req.description,
            status="COMPLETED",
            risk_tier="LOW",
            final_risk_score=rule_result["rule_score"],
            decision="APPROVE",
            initiated_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            processing_time_ms=2.0,
        )
        db.add(txn)
        await db.flush()

        sender.balance = float(sender.balance) - req.amount
        sender.available_balance = float(sender.available_balance) - req.amount
        sender.total_debited = float(sender.total_debited) + req.amount
        sender.today_spend = float(sender.today_spend) + req.amount

        risk_detail = TransactionRiskDetail(
            transaction_id=txn.id,
            rule_engine_score=rule_result["rule_score"],
            core_fusion_score=rule_result["rule_score"],
        )
        db.add(risk_detail)

        await create_notification(db, sender.customer_id, "Payment Successful", f"₹{req.amount:,.0f} sent to {txn.receiver_name}", "PAYMENT", txn.id)

        await db.commit()

        await manager.broadcast({
            "event": "new_transaction",
            "transaction_id": txn.transaction_id,
            "customer_name": customer.full_name if customer else "Unknown",
            "amount": req.amount,
            "decision": "APPROVE",
            "risk_tier": "LOW",
            "final_risk_score": rule_result["rule_score"],
            "fraud_category": None,
            "timestamp": str(datetime.now(timezone.utc)),
            "evidence": rule_result["evidence"],
        })

        return {
            "status": "SUCCESS",
            "transaction_id": txn.transaction_id,
            "amount": req.amount,
            "receiver_name": txn.receiver_name,
            "message": "Payment successful!",
        }

    force_high = rule_result["force_high_risk"]

    start_time = datetime.now(timezone.utc)
    ml_scores = scoring_service.score(features)
    processing_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000

    final_score = ml_scores["final_risk_score"]
    all_evidence = rule_result["evidence"] + (
        [f"Model disagreement: XGBoost={ml_scores['xgboost_score']:.2f}, AutoEncoder={ml_scores['autoencoder_score']:.2f}"] if ml_scores["quantum_invoked"] else []
    )

    if force_high:
        risk_tier = "HIGH"
    elif final_score < 0.30:
        risk_tier = "LOW"
    elif final_score < 0.75:
        risk_tier = "MEDIUM"
    elif final_score < 0.90:
        risk_tier = "HIGH"
    else:
        risk_tier = "CRITICAL"

    receiver_name = req.receiver_upi_id.split("@")[0].replace(".", " ").title()
    txn = Transaction(
        transaction_id=generate_txn_id(),
        sender_account_id=sender.id,
        receiver_account_id=None,
        sender_upi_id=req.sender_upi_id,
        receiver_upi_id=req.receiver_upi_id,
        receiver_name=receiver_name,
        amount=req.amount,
        merchant_name=req.merchant_name,
        merchant_category=req.merchant_category,
        merchant_risk_score=req.merchant_risk_score,
        description=req.description,
        status="PENDING_OTP" if final_score < 0.90 else "FRAUD_BLOCKED",
        risk_tier=risk_tier,
        final_risk_score=final_score,
        fraud_category=ml_scores["fraud_category"] if final_score > 0.5 else None,
        decision="PENDING",
        initiated_at=datetime.now(timezone.utc),
        processing_time_ms=processing_ms,
    )
    db.add(txn)
    await db.flush()

    risk_detail = TransactionRiskDetail(
        transaction_id=txn.id,
        rule_engine_score=ml_scores["rule_engine_score"],
        xgboost_score=ml_scores["xgboost_score"],
        autoencoder_score=ml_scores["autoencoder_score"],
        graph_ai_score=ml_scores["graph_ai_score"],
        classical_svm_score=ml_scores["classical_svm_score"],
        quantum_score=ml_scores["quantum_score"],
        quantum_invoked=ml_scores["quantum_invoked"],
        quantum_reason=ml_scores["quantum_reason"],
        core_fusion_score=ml_scores["core_fusion_score"],
        amount_ratio=features["amount_ratio"],
        distance_km=distance,
        impossible_travel=bool(features["impossible_travel"]),
        night_transaction=bool(features["night_transaction"]),
        velocity_risk=features["velocity_risk"],
        device_risk=features["device_risk"],
        behavioral_risk=features["behavioral_risk"],
        evidence=str(all_evidence),
    )
    db.add(risk_detail)

    home_city_name = "Chennai"
    for city_name, (clat, clon) in HOME_CITIES.items():
        if abs(clat - home_lat) < 0.01 and abs(clon - home_lon) < 0.01:
            home_city_name = city_name
            break

    loc = TransactionLocation(
        transaction_id=txn.id,
        customer_id=sender.customer_id,
        ip_address=req.ip_address,
        city=home_city_name,
        latitude=req.latitude,
        longitude=req.longitude,
        distance_from_home_km=distance,
        ip_risk_score=0.1,
    )
    db.add(loc)

    existing_dev.total_transactions = (existing_dev.total_transactions or 0) + 1
    existing_dev.last_seen = datetime.now(timezone.utc)

    if risk_tier == "LOW":
        txn.status = "COMPLETED"
        txn.decision = "APPROVE"
        txn.completed_at = datetime.now(timezone.utc)

        sender.balance = float(sender.balance) - req.amount
        sender.available_balance = float(sender.available_balance) - req.amount
        sender.total_debited = float(sender.total_debited) + req.amount
        sender.today_spend = float(sender.today_spend) + req.amount

        await create_notification(db, sender.customer_id, "Payment Successful", f"₹{req.amount:,.0f} sent to {txn.receiver_name}", "PAYMENT", txn.id)

        await db.commit()

        await manager.broadcast({
            "event": "new_transaction",
            "transaction_id": txn.transaction_id,
            "customer_name": customer.full_name if customer else "Unknown",
            "amount": req.amount,
            "decision": "APPROVE",
            "risk_tier": "LOW",
            "final_risk_score": final_score,
            "fraud_category": None,
            "timestamp": str(datetime.now(timezone.utc)),
            "evidence": all_evidence,
        })

        return {
            "status": "SUCCESS",
            "transaction_id": txn.transaction_id,
            "amount": req.amount,
            "receiver_name": txn.receiver_name,
            "message": "Payment successful!",
        }

    if final_score >= 0.90:
        sender.is_frozen = True
        sender.freeze_reason = f"Fraud detected: {ml_scores['fraud_category']}"
        sender.frozen_at = datetime.now(timezone.utc)
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"
        txn.failed_at = datetime.now(timezone.utc)

        case_number = generate_case_number()
        llm_data = {
            "customer_name": customer.full_name if customer else "Unknown",
            "customer_city": customer.city if customer else "Unknown",
            "amount": req.amount,
            "avg_daily_spend": float(sender.avg_daily_spend),
            "amount_ratio": features["amount_ratio"],
            "new_device": new_device_flag,
            "transaction_city": "Chennai",
            "distance_km": distance,
            "hour": req.hour,
            "night": bool(features["night_transaction"]),
            "failed_attempts": 0,
            "evidence_list": "; ".join(all_evidence[:5]),
            "xgboost_score": ml_scores["xgboost_score"],
            "autoencoder_score": ml_scores["autoencoder_score"],
            "graph_score": ml_scores["graph_ai_score"],
            "quantum_score": ml_scores.get("quantum_score", 0),
            "final_risk_score": final_score,
            "decision": "BLOCK_AND_FREEZE",
            "fraud_category": ml_scores["fraud_category"],
        }
        llm_report = await generate_llm_report(llm_data)
        risk_detail.llm_report = llm_report

        fraud_case = FraudCase(
            case_number=case_number,
            transaction_id=txn.id,
            customer_id=sender.customer_id,
            case_type=ml_scores["fraud_category"],
            severity="CRITICAL",
            status="OPEN",
            amount_at_risk=req.amount,
            llm_report=llm_report,
            evidence_summary=str(all_evidence),
        )
        db.add(fraud_case)

        await create_notification(db, sender.customer_id, "Account Frozen", f"Your account has been frozen due to suspicious activity. Case: {case_number}. Please visit your nearest branch.", "SECURITY_ALERT", txn.id)

        await db.commit()

        await manager.broadcast({
            "event": "new_transaction",
            "transaction_id": txn.transaction_id,
            "customer_name": customer.full_name if customer else "Unknown",
            "amount": req.amount,
            "decision": "BLOCK_AND_FREEZE",
            "risk_tier": risk_tier,
            "final_risk_score": final_score,
            "fraud_category": ml_scores["fraud_category"],
            "timestamp": str(datetime.now(timezone.utc)),
            "xgboost_score": ml_scores["xgboost_score"],
            "autoencoder_score": ml_scores["autoencoder_score"],
            "graph_score": ml_scores["graph_ai_score"],
            "quantum_score": ml_scores.get("quantum_score"),
            "evidence": all_evidence,
            "llm_report": llm_report,
            "case_number": case_number,
        })

        return {
            "status": "ACCOUNT_FROZEN",
            "transaction_id": txn.transaction_id,
            "case_number": case_number,
            "final_risk_score": final_score,
            "message": "Account has been frozen due to suspected fraud. Please visit your nearest branch.",
        }

    if final_score >= 0.75:
        otp_code, otp_record, email_token = await create_otp_with_email(
            db, txn.id, sender.customer_id,
            customer.phone if customer else "+910000000000",
            customer.email if customer else "test@quantumbank.com",
            customer.full_name if customer else "Customer",
            req.amount, txn.receiver_name, req.merchant_name,
            "Web Browser" if new_device_flag else "Trusted Device",
            f"{distance:.0f}km from home",
        )
        print(f"\n{'='*44}")
        print(f"  Quantum Bank OTP Verification")
        print(f"  Customer    : {customer.full_name if customer else 'Unknown'}")
        print(f"  Transaction : {txn.transaction_id}")
        print(f"  Amount      : INR {req.amount:,.0f}")
        print(f"  Risk Score  : {final_score:.2f} (HIGH)")
        print(f"  OTP         : {otp_code}")
        print(f"  Expires In  : {OTP_EXPIRE_SECONDS // 60} minutes")
        print(f"{'='*44}\n")
        await log_otp_event(db, "OTP_GENERATED_HIGH_RISK", txn.id, sender.customer_id,
            details={"amount": req.amount, "risk_score": final_score, "method": "email"})
        txn.status = "PENDING_BIOMETRIC"
        txn.decision = "REQUIRE_BIOMETRIC"
        await create_notification(db, sender.customer_id, "Biometric Verification Required", f"Your transaction of ₹{req.amount:,.0f} requires biometric verification.", "SECURITY_ALERT", txn.id)
        await db.commit()

        await manager.broadcast({
            "event": "new_transaction",
            "transaction_id": txn.transaction_id,
            "customer_name": customer.full_name if customer else "Unknown",
            "amount": req.amount,
            "decision": "BIOMETRIC_REQUIRED",
            "risk_tier": risk_tier,
            "final_risk_score": final_score,
            "fraud_category": ml_scores["fraud_category"],
            "timestamp": str(datetime.now(timezone.utc)),
            "xgboost_score": ml_scores["xgboost_score"],
            "autoencoder_score": ml_scores["autoencoder_score"],
            "graph_score": ml_scores["graph_ai_score"],
            "quantum_score": ml_scores.get("quantum_score"),
            "evidence": all_evidence,
        })

        return {
            "status": "BIOMETRIC_REQUIRED",
            "transaction_id": txn.transaction_id,
            "final_risk_score": final_score,
            "otp_sent_to": customer.phone[:5] + " XXXXX" if customer and customer.phone else "+91XXXXX",
            "message": "Biometric verification required",
        }

    otp_code, otp_record, email_token = await create_otp_with_email(
        db, txn.id, sender.customer_id,
        customer.phone if customer else "+910000000000",
        customer.email if customer else "test@quantumbank.com",
        customer.full_name if customer else "Customer",
        req.amount, txn.receiver_name, req.merchant_name,
        "Web Browser" if new_device_flag else "Trusted Device",
        f"{distance:.0f}km from home",
    )
    print(f"\n{'='*44}")
    print(f"  Quantum Bank OTP Verification")
    print(f"  Customer    : {customer.full_name if customer else 'Unknown'}")
    print(f"  Transaction : {txn.transaction_id}")
    print(f"  Amount      : INR {req.amount:,.0f}")
    print(f"  Risk Score  : {final_score:.2f} ({risk_tier})")
    print(f"  OTP         : {otp_code}")
    print(f"  Expires In  : {OTP_EXPIRE_SECONDS // 60} minute(s)")
    print(f"{'='*44}\n")
    await log_otp_event(db, "OTP_GENERATED", txn.id, sender.customer_id,
        details={"amount": req.amount, "risk_score": final_score, "method": "email"})
    txn.status = "PENDING_OTP"
    txn.decision = "REQUIRE_OTP"
    await create_notification(db, sender.customer_id, "OTP Sent", f"An OTP has been sent to your registered phone for ₹{req.amount:,.0f} transaction.", "SECURITY_ALERT", txn.id)
    await db.commit()

    await manager.broadcast({
        "event": "new_transaction",
        "transaction_id": txn.transaction_id,
        "customer_name": customer.full_name if customer else "Unknown",
        "amount": req.amount,
        "decision": "OTP_REQUIRED",
        "risk_tier": risk_tier,
        "final_risk_score": final_score,
        "fraud_category": ml_scores["fraud_category"],
        "timestamp": str(datetime.now(timezone.utc)),
        "xgboost_score": ml_scores["xgboost_score"],
        "autoencoder_score": ml_scores["autoencoder_score"],
        "graph_score": ml_scores["graph_ai_score"],
        "quantum_score": ml_scores.get("quantum_score"),
        "evidence": all_evidence,
    })

    return {
        "status": "OTP_REQUIRED",
        "transaction_id": txn.transaction_id,
        "final_risk_score": final_score,
        "otp_sent_to": customer.phone[:5] + " XXXXX" if customer and customer.phone else "+91XXXXX",
        "message": "OTP sent to your registered phone",
    }


@router.post("/verify-otp")
async def verify_otp_endpoint(req: VerifyOTPRequest, db: AsyncSession = Depends(get_db)):
    txn_result = await db.execute(select(Transaction).where(Transaction.transaction_id == req.transaction_id))
    txn = txn_result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    verification = await verify_otp(db, txn.id, req.otp_entered)

    if verification["reason"] == "EXPIRED_FREEZE":
        acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id))
        account = acc_result.scalar_one_or_none()
        if account:
            account.is_frozen = True
            account.freeze_reason = "Transaction cancelled — OTP not entered within the allowed time"
            account.frozen_at = datetime.now(timezone.utc)
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"
        txn.failed_at = datetime.now(timezone.utc)
        case_number = generate_case_number()
        fraud_case = FraudCase(
            case_number=case_number, transaction_id=txn.id, customer_id=account.customer_id if account else txn.sender_account_id,
            case_type="OTP_EXPIRY", severity="HIGH", status="OPEN", amount_at_risk=float(txn.amount),
        )
        db.add(fraud_case)
        await create_notification(db, account.customer_id if account else txn.sender_account_id, "Account Frozen", f"Transaction cancelled — OTP not entered within the allowed time. Case: {case_number}", "SECURITY_ALERT", txn.id)
        await db.commit()
        return {"status": "EXPIRED_FREEZE", "case_number": case_number, "message": "Transaction cancelled — OTP not entered within the allowed time"}

    if verification["reason"] == "ATTEMPTS_EXCEEDED_FREEZE":
        acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id))
        account = acc_result.scalar_one_or_none()
        if account:
            account.is_frozen = True
            account.freeze_reason = "Account frozen — multiple incorrect OTP attempts"
            account.frozen_at = datetime.now(timezone.utc)
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"
        txn.failed_at = datetime.now(timezone.utc)
        case_number = generate_case_number()
        fraud_case = FraudCase(
            case_number=case_number, transaction_id=txn.id, customer_id=account.customer_id if account else txn.sender_account_id,
            case_type="OTP_EXHAUSTED", severity="HIGH", status="OPEN", amount_at_risk=float(txn.amount),
        )
        db.add(fraud_case)
        await create_notification(db, account.customer_id if account else txn.sender_account_id, "Account Frozen", f"Account frozen — multiple incorrect OTP attempts. Case: {case_number}", "SECURITY_ALERT", txn.id)
        await db.commit()
        return {"status": "ATTEMPTS_EXCEEDED_FREEZE", "case_number": case_number, "message": "Account frozen — multiple incorrect OTP attempts"}

    if verification["reason"] == "WRONG_OTP":
        await db.commit()
        return {"status": "WRONG_OTP", "message": verification["message"], "attempts_remaining": verification.get("attempts_remaining", 0)}

    if verification["reason"] == "VERIFIED":
        txn.status = "COMPLETED"
        txn.decision = "APPROVE"
        txn.completed_at = datetime.now(timezone.utc)

        acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id).with_for_update())
        account = acc_result.scalar_one_or_none()
        if account:
            account.balance = float(account.balance) - float(txn.amount)
            account.available_balance = float(account.available_balance) - float(txn.amount)
            account.total_debited = float(account.total_debited) + float(txn.amount)
            account.today_spend = float(account.today_spend) + float(txn.amount)

        customer_id = account.customer_id if account else txn.sender_account_id
        await create_notification(db, customer_id, "Payment Successful", f"₹{float(txn.amount):,.0f} sent to {txn.receiver_name}", "PAYMENT", txn.id)
        await db.commit()

        await manager.broadcast({
            "event": "transaction_update",
            "transaction_id": txn.transaction_id,
            "status": "COMPLETED",
            "decision": "APPROVE",
            "message": "OTP verified, transaction approved",
        })

        return {"status": "SUCCESS", "transaction_id": txn.transaction_id, "message": "Payment successful!"}


@router.post("/cancel-otp")
async def cancel_otp_endpoint(req: CancelOTPRequest, db: AsyncSession = Depends(get_db)):
    txn_result = await db.execute(select(Transaction).where(Transaction.transaction_id == req.transaction_id))
    txn = txn_result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.status not in ("PENDING_OTP", "PENDING_BIOMETRIC"):
        return {"status": "NO_ACTION", "message": "Transaction is not waiting for OTP"}

    cancellation = await cancel_otp(db, txn.id)

    if cancellation["cancelled"] and cancellation["reason"] in ("EXPIRED_FREEZE", "CANCELLED_FREEZE"):
        acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id))
        account = acc_result.scalar_one_or_none()
        if account:
            account.is_frozen = True
            account.freeze_reason = "Transaction cancelled — OTP not entered within the allowed time"
            account.frozen_at = datetime.now(timezone.utc)
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"
        txn.failed_at = datetime.now(timezone.utc)
        case_number = generate_case_number()
        fraud_case = FraudCase(
            case_number=case_number, transaction_id=txn.id,
            customer_id=account.customer_id if account else txn.sender_account_id,
            case_type="OTP_EXPIRY", severity="HIGH", status="OPEN",
            amount_at_risk=float(txn.amount),
        )
        db.add(fraud_case)
        await create_notification(
            db,
            account.customer_id if account else txn.sender_account_id,
            "Account Frozen",
            f"Transaction cancelled — OTP not entered within the allowed time. Case: {case_number}",
            "SECURITY_ALERT",
            txn.id,
        )
        await log_otp_event(db, "OTP_CANCELLED_TIMEOUT", txn.id,
            account.customer_id if account else txn.sender_account_id,
            details={"case_number": case_number})
        await db.commit()

        await manager.broadcast({
            "event": "transaction_update",
            "transaction_id": txn.transaction_id,
            "status": "FRAUD_BLOCKED",
            "decision": "BLOCK_AND_FREEZE",
            "message": "OTP timeout — transaction cancelled",
        })

        return {
            "status": "CANCELLED_FREEZE",
            "case_number": case_number,
            "message": "Transaction cancelled — OTP not entered within the allowed time",
        }

    await db.commit()
    return {"status": "NO_ACTION", "message": cancellation.get("message", "No action needed")}


@router.post("/verify-biometric")
async def verify_biometric(req: VerifyBiometricRequest, db: AsyncSession = Depends(get_db)):
    txn_result = await db.execute(select(Transaction).where(Transaction.transaction_id == req.transaction_id))
    txn = txn_result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    bio_log = BiometricLog(
        transaction_id=txn.id,
        customer_id=txn.sender_account_id,
        biometric_type=req.biometric_type,
        result=req.result,
        confidence_score=req.confidence_score,
        attempt_number=1,
    )
    db.add(bio_log)

    if req.result == "FAILED" or req.confidence_score < 0.85:
        bio_log.failure_reason = "Biometric verification failed" if req.result == "FAILED" else "Confidence score too low"
        txn.status = "FRAUD_BLOCKED"
        txn.decision = "BLOCK_AND_FREEZE"

        acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id))
        account = acc_result.scalar_one_or_none()
        if account:
            account.is_frozen = True
            account.freeze_reason = "Biometric verification failed"
            account.frozen_at = datetime.now(timezone.utc)

        case_number = generate_case_number()
        fraud_case = FraudCase(
            case_number=case_number, transaction_id=txn.id, customer_id=account.customer_id if account else txn.sender_account_id,
            case_type="BIOMETRIC_FAIL", severity="HIGH", status="OPEN", amount_at_risk=float(txn.amount),
        )
        db.add(fraud_case)
        await create_notification(db, account.customer_id if account else txn.sender_account_id, "Account Frozen", f"Biometric verification failed. Case: {case_number}", "SECURITY_ALERT", txn.id)
        await db.commit()
        return {"status": "BIOMETRIC_FAILED_FREEZE", "case_number": case_number, "message": "Biometric verification failed. Account frozen."}

    txn.status = "COMPLETED"
    txn.decision = "APPROVE"
    txn.completed_at = datetime.now(timezone.utc)

    acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id).with_for_update())
    account = acc_result.scalar_one_or_none()
    if account:
        account.balance = float(account.balance) - float(txn.amount)
        account.available_balance = float(account.available_balance) - float(txn.amount)
        account.total_debited = float(account.total_debited) + float(txn.amount)
        account.today_spend = float(account.today_spend) + float(txn.amount)

    cust_result = await db.execute(select(Customer).join(Account, Account.customer_id == Customer.id).where(Account.id == txn.sender_account_id))
    customer = cust_result.scalar_one_or_none()
    await create_notification(db, account.customer_id if account else txn.sender_account_id, "Payment Successful", f"₹{float(txn.amount):,.0f} sent to {txn.receiver_name} (Biometric verified)", "PAYMENT", txn.id)
    await db.commit()

    await manager.broadcast({
        "event": "transaction_update",
        "transaction_id": txn.transaction_id,
        "status": "COMPLETED",
        "decision": "APPROVE",
        "message": "Biometric verified, transaction approved",
    })

    return {"status": "SUCCESS", "transaction_id": txn.transaction_id, "message": "Payment successful (biometric verified)!"}


@router.get("/{transaction_id}")
async def get_transaction(
    transaction_id: str,
    customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Transaction).where(Transaction.transaction_id == transaction_id))
    txn = result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    risk_detail = None
    if txn.risk_details:
        rd = txn.risk_details
        risk_detail = {
            "rule_engine_score": rd.rule_engine_score,
            "xgboost_score": rd.xgboost_score,
            "autoencoder_score": rd.autoencoder_score,
            "graph_ai_score": rd.graph_ai_score,
            "classical_svm_score": rd.classical_svm_score,
            "quantum_score": rd.quantum_score,
            "quantum_invoked": rd.quantum_invoked,
            "quantum_reason": rd.quantum_reason,
            "core_fusion_score": rd.core_fusion_score,
            "amount_ratio": rd.amount_ratio,
            "distance_km": rd.distance_km,
            "impossible_travel": rd.impossible_travel,
            "night_transaction": rd.night_transaction,
            "velocity_risk": rd.velocity_risk,
            "device_risk": rd.device_risk,
            "behavioral_risk": rd.behavioral_risk,
            "evidence": rd.evidence,
            "llm_report": rd.llm_report,
        }

    return {
        "id": str(txn.id),
        "transaction_id": txn.transaction_id,
        "amount": float(txn.amount),
        "currency": txn.currency,
        "transaction_type": txn.transaction_type,
        "merchant_name": txn.merchant_name,
        "merchant_category": txn.merchant_category,
        "receiver_name": txn.receiver_name,
        "receiver_upi_id": txn.receiver_upi_id,
        "sender_upi_id": txn.sender_upi_id,
        "status": txn.status,
        "risk_tier": txn.risk_tier,
        "final_risk_score": txn.final_risk_score,
        "fraud_category": txn.fraud_category,
        "decision": txn.decision,
        "processing_time_ms": txn.processing_time_ms,
        "initiated_at": str(txn.initiated_at) if txn.initiated_at else None,
        "completed_at": str(txn.completed_at) if txn.completed_at else None,
        "risk_details": risk_detail,
    }


class VerifyEmailRequest(BaseModel):
    token: str


class ResendOTPEmailRequest(BaseModel):
    transaction_id: str


@router.post("/verify-email")
async def verify_email_token(req: VerifyEmailRequest, db: AsyncSession = Depends(get_db)):
    payload = decode_otp_email_token(req.token)
    if not payload:
        raise HTTPException(status_code=400, detail="Invalid or expired verification link")

    otp_record_id = uuid.UUID(payload.get("otp_id"))
    transaction_id_str = uuid.UUID(payload.get("txn_id"))

    result = await db.execute(select(OTPRecord).where(OTPRecord.id == otp_record_id))
    record = result.scalar_one_or_none()
    if not record:
        raise HTTPException(status_code=404, detail="OTP record not found")

    if record.email_token_used:
        raise HTTPException(status_code=400, detail="This verification link has already been used")

    now = datetime.now(timezone.utc)
    if now > record.expires_at.replace(tzinfo=timezone.utc) if record.expires_at.tzinfo is None else now > record.expires_at:
        record.is_expired = True
        await db.commit()
        raise HTTPException(status_code=400, detail="Verification link has expired. Please request a new OTP.")

    record.email_token_used = True
    record.email_clicked_at = now
    await db.flush()

    txn_result = await db.execute(select(Transaction).where(Transaction.id == transaction_id_str))
    txn = txn_result.scalar_one_or_none()

    await log_otp_event(db, "EMAIL_LINK_CLICKED", record.transaction_id, record.customer_id,
        details={"otp_record_id": str(otp_record_id)})

    await db.commit()

    return {
        "status": "VALID",
        "transaction_id": txn.transaction_id if txn else transaction_id_str,
        "amount": float(txn.amount) if txn else 0,
        "receiver_name": txn.receiver_name if txn else "",
        "merchant_name": txn.merchant_name if txn else "",
        "message": "Verification link validated. Enter your OTP to complete verification.",
    }


@router.post("/resend-otp-email")
async def resend_otp_email(req: ResendOTPEmailRequest, db: AsyncSession = Depends(get_db)):
    txn_result = await db.execute(select(Transaction).where(Transaction.transaction_id == req.transaction_id))
    txn = txn_result.scalar_one_or_none()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if txn.status not in ("PENDING_OTP", "PENDING_BIOMETRIC"):
        raise HTTPException(status_code=400, detail="Transaction does not require OTP verification")

    acc_result = await db.execute(select(Account).where(Account.id == txn.sender_account_id))
    account = acc_result.scalar_one_or_none()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    cust_result = await db.execute(select(Customer).where(Customer.id == account.customer_id))
    customer = cust_result.scalar_one_or_none()

    old_result = await db.execute(
        select(OTPRecord).where(
            OTPRecord.transaction_id == txn.id,
            OTPRecord.is_verified == False,
        ).order_by(OTPRecord.generated_at.desc())
    )
    old_record = old_result.scalar_one_or_none()
    if old_record:
        old_record.is_expired = True

    otp_code, otp_record, email_token = await create_otp_with_email(
        db, txn.id, account.customer_id,
        customer.phone if customer else "+910000000000",
        customer.email if customer else "test@quantumbank.com",
        customer.full_name if customer else "Customer",
        float(txn.amount), txn.receiver_name, txn.merchant_name,
        "Web Browser",
        "Resent",
    )

    await log_otp_event(db, "OTP_RESENT", txn.id, account.customer_id,
        details={"amount": float(txn.amount)})

    await db.commit()

    return {
        "status": "OTP_RESENT",
        "transaction_id": txn.transaction_id,
        "otp_sent_to": customer.email[:3] + "***" + customer.email.split("@")[1] if customer and customer.email else "***",
        "message": "A new verification email has been sent",
    }
