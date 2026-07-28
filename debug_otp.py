"""Quick debug: test OTP expiry path"""
import requests, time, asyncio, asyncpg, ssl as _ssl

BASE = "http://localhost:8000"
DB_URL = "postgresql://neondb_owner:npg_UET3iN9xcKtP@ep-late-rain-ayllyyj7.c-5.us-east-2.aws.neon.tech/neondb"

r = requests.post(f"{BASE}/api/auth/customer/login", json={
    "email": "arjun@quantumbank.com", "password": "password123"
}, timeout=30)
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}

acct = requests.get(f"{BASE}/api/customer/account", headers=h, timeout=30).json()
upi = acct["upi_id"]
print(f"UPI: {upi}")

r = requests.post(f"{BASE}/api/transaction/initiate", json={
    "sender_upi_id": upi, "receiver_upi_id": "priya@quantumbank",
    "amount": 400, "pin": "123456", "device_fingerprint": "test-dev",
    "latitude": 13.0827, "longitude": 80.2707, "ip_address": "127.0.0.1",
    "hour": 12, "merchant_name": "Test", "merchant_category": "General",
    "merchant_risk_score": 0.2
}, timeout=30)
print(f"Initiate: {r.status_code}")
result = r.json()
print(f"  Status: {result.get('status')}")
txn_id = result.get("transaction_id", "")

if result.get("status") == "OTP_REQUIRED" and txn_id:
    ctx = _ssl.create_default_context()
    async def fetch_otp():
        conn = await asyncpg.connect(DB_URL, ssl=ctx)
        row = await conn.fetchrow(
            "SELECT o.otp_code FROM otp_records o JOIN transactions t ON o.transaction_id = t.id WHERE t.transaction_id = $1 ORDER BY o.generated_at DESC LIMIT 1",
            txn_id
        )
        await conn.close()
        return row["otp_code"] if row else None

    otp = asyncio.run(fetch_otp())
    print(f"Real OTP: {otp}")

    # Test correct OTP
    r2 = requests.post(f"{BASE}/api/transaction/verify-otp", json={
        "transaction_id": txn_id, "otp_entered": otp, "device_fingerprint": "test-dev"
    }, timeout=60)
    print(f"Correct OTP: {r2.status_code} -> {r2.text[:300]}")
else:
    print(f"Unexpected: {result}")
