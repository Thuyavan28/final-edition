from __future__ import annotations

import logging
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any

from jose import jwt

from backend.core.config import (
    CUSTOMER_APP_URL,
    FROM_EMAIL,
    FROM_NAME,
    SMTP_HOST,
    SMTP_PASS,
    SMTP_PORT,
    SMTP_USER,
    OTP_EMAIL_TOKEN_EXPIRE_MINUTES,
    OTP_EMAIL_TOKEN_SECRET,
)

logger = logging.getLogger(__name__)


def create_otp_email_token(otp_record_id: str, transaction_id: str, customer_id: str) -> str:
    payload = {
        "otp_id": otp_record_id,
        "txn_id": transaction_id,
        "cust_id": customer_id,
        "type": "otp_verify",
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=OTP_EMAIL_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, OTP_EMAIL_TOKEN_SECRET, algorithm="HS256")


def decode_otp_email_token(token: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, OTP_EMAIL_TOKEN_SECRET, algorithms=["HS256"])
        if payload.get("type") != "otp_verify":
            return None
        return payload
    except Exception:
        return None


def _build_confirmation_email_html(
    customer_name: str,
    amount: float,
    receiver_name: str,
    merchant_name: str,
    device_info: str,
    location_info: str,
    transaction_time: str,
    verify_url: str,
    otp_code: str,
) -> str:
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#f4f6f9;font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;padding:40px 20px;">
<tr><td align="center">
<table width="600" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.08);">
  <tr><td style="background:linear-gradient(135deg,#2563eb,#7c3aed);padding:32px 40px;text-align:center;">
    <h1 style="color:#fff;margin:0;font-size:24px;font-weight:700;letter-spacing:-0.5px;">Quantum Bank</h1>
    <p style="color:rgba(255,255,255,0.8);margin:8px 0 0;font-size:13px;">AI &amp; Quantum Powered Security</p>
  </td></tr>
  <tr><td style="padding:32px 40px;">
    <h2 style="color:#1e293b;margin:0 0 8px;font-size:20px;">Transaction Verification Required</h2>
    <p style="color:#64748b;margin:0 0 24px;font-size:14px;">Hi {customer_name}, we detected a transaction that requires your verification.</p>

    <table width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;margin-bottom:24px;">
      <tr><td style="padding:20px 24px;">
        <table width="100%" cellpadding="0" cellspacing="0">
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Amount</td><td style="color:#1e293b;font-size:15px;font-weight:700;text-align:right;padding:4px 0;">₹{amount:,.0f}</td></tr>
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Recipient</td><td style="color:#1e293b;font-size:14px;text-align:right;padding:4px 0;">{receiver_name}</td></tr>
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Merchant</td><td style="color:#1e293b;font-size:14px;text-align:right;padding:4px 0;">{merchant_name}</td></tr>
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Device</td><td style="color:#1e293b;font-size:14px;text-align:right;padding:4px 0;">{device_info}</td></tr>
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Location</td><td style="color:#1e293b;font-size:14px;text-align:right;padding:4px 0;">{location_info}</td></tr>
          <tr><td style="color:#64748b;font-size:13px;padding:4px 0;">Time</td><td style="color:#1e293b;font-size:14px;text-align:right;padding:4px 0;">{transaction_time}</td></tr>
        </table>
      </td></tr>
    </table>

    <p style="color:#475569;font-size:14px;margin:0 0 8px;">Click the button below to verify this transaction. You will receive a 6-digit OTP on the next page.</p>

    <table width="100%" cellpadding="0" cellspacing="0" style="margin:24px 0;">
      <tr><td align="center">
        <a href="{verify_url}" style="display:inline-block;background:linear-gradient(135deg,#2563eb,#7c3aed);color:#ffffff;text-decoration:none;padding:14px 48px;border-radius:10px;font-size:16px;font-weight:600;letter-spacing:0.3px;">Verify Transaction</a>
      </td></tr>
    </table>

    <p style="color:#94a3b8;font-size:12px;margin:0 0 8px;">This link expires in {OTP_EMAIL_TOKEN_EXPIRE_MINUTES} minutes. If you did not initiate this transaction, do NOT click the link and contact us immediately at 1800-123-4567.</p>
    <p style="color:#94a3b8;font-size:12px;margin:0;">For your security, your OTP code is: <strong style="color:#1e293b;letter-spacing:2px;">{otp_code}</strong></p>
  </td></tr>
  <tr><td style="background:#f8fafc;padding:20px 40px;text-align:center;border-top:1px solid #e2e8f0;">
    <p style="color:#94a3b8;font-size:11px;margin:0;">Quantum Bank — AI &amp; Quantum Powered Fraud Detection</p>
    <p style="color:#cbd5e1;font-size:10px;margin:4px 0 0;">This is a security notification. Do not reply to this email.</p>
  </td></tr>
</table>
</td></tr></table>
</body></html>"""


async def send_otp_confirmation_email(
    to_email: str,
    customer_name: str,
    amount: float,
    receiver_name: str,
    merchant_name: str,
    device_info: str,
    location_info: str,
    transaction_time: str,
    email_token: str,
    otp_code: str,
) -> bool:
    verify_url = f"{CUSTOMER_APP_URL}/verify-email?token={email_token}"

    html_body = _build_confirmation_email_html(
        customer_name=customer_name,
        amount=amount,
        receiver_name=receiver_name,
        merchant_name=merchant_name,
        device_info=device_info,
        location_info=location_info,
        transaction_time=transaction_time,
        verify_url=verify_url,
        otp_code=otp_code,
    )

    if not SMTP_HOST or not SMTP_USER:
        logger.warning("[EMAIL] SMTP not configured. Confirmation email logged to console.")
        logger.info(f"[EMAIL] To: {to_email} | Subject: Verify your ₹{amount:,.0f} transaction | URL: {verify_url}")
        return True

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"Verify your ₹{amount:,.0f} transaction — Quantum Bank"
        msg["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
        msg["To"] = to_email
        msg.attach(MIMEText(html_body, "html"))

        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.starttls(context=context)
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(FROM_EMAIL, to_email, msg.as_string())

        logger.info(f"[EMAIL] Confirmation email sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"[EMAIL] Failed to send email to {to_email}: {e}")
        return False
