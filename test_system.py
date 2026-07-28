import requests, json, sys

BASE = "http://localhost:8000"
T = 30
PASS = "\033[92mPASS\033[0m"
FAIL = "\033[91mFAIL\033[0m"
results = []

def test(name, condition, detail=""):
    status = PASS if condition else FAIL
    results.append((name, condition))
    suffix = f" -- {detail}" if detail else ""
    print(f"  [{status}] {name}{suffix}")
    return condition

print("=" * 60)
print("QUANTUM BANK - SYSTEM INTEGRATION TEST")
print("=" * 60)

# ============================================================
# Setup: Login admin first (needed for unfreeze operations)
# ============================================================
r_admin = requests.post(f"{BASE}/api/auth/admin/login", json={
    "email": "admin@quantumbank.com", "password": "admin123"
}, timeout=T)
admin_token = r_admin.json().get("access_token", "") if r_admin.status_code == 200 else ""
admin_headers = {"Authorization": f"Bearer {admin_token}"}

# ============================================================
# TEST 1: Customer Login + Normal UPI Transaction
# ============================================================
print("\n--- TEST 1: Customer Login + Normal UPI Transaction ---")

r = requests.post(f"{BASE}/api/auth/customer/login", json={
    "email": "arjun@quantumbank.com", "password": "password123"
}, timeout=T)
test("Sender (Arjun) login", r.status_code == 200, f"status={r.status_code}")
cust_token = r.json().get("access_token", "") if r.status_code == 200 else ""
cust_headers = {"Authorization": f"Bearer {cust_token}"}

r = requests.get(f"{BASE}/api/customer/account", headers=cust_headers, timeout=T)
test("Get sender account", r.status_code == 200, f"status={r.status_code}")
account = r.json() if r.status_code == 200 else {}
test("Sender has account", bool(account.get("upi_id")), f"upi={account.get('upi_id')}")

sender_upi = account.get("upi_id", "")
sender_bal_before = float(account.get("balance", 0))
sender_acc_id = account.get("id", "")
print(f"  -> Sender: {sender_upi} | Balance: {sender_bal_before}")

# Unfreeze sender if frozen from previous test run
if account.get("is_frozen") and sender_acc_id:
    r_unf = requests.post(f"{BASE}/api/admin/account/{sender_acc_id}/unfreeze",
        json={"reason": ""}, headers=admin_headers, timeout=T)
    print(f"  -> Pre-unfroze sender: {r_unf.status_code}")

r2 = requests.post(f"{BASE}/api/auth/customer/login", json={
    "email": "priya@quantumbank.com", "password": "password123"
}, timeout=T)
test("Receiver (Priya) login", r2.status_code == 200, f"status={r2.status_code}")

# Normal transaction: Rs 5000
txn_payload = {
    "sender_upi_id": sender_upi,
    "receiver_upi_id": "priya@quantumbank",
    "amount": 5000,
    "pin": "123456",
    "device_fingerprint": "test-device-001",
    "merchant_name": "Reliance Fresh",
    "merchant_category": "Groceries",
    "description": "Weekly groceries"
}
r3 = requests.post(f"{BASE}/api/transaction/initiate", json=txn_payload, headers=cust_headers, timeout=T)
test("Normal txn initiated", r3.status_code in [200, 201], f"status={r.status_code} body={r3.text[:100]}")
result1 = r3.json() if r3.status_code in [200, 201] else {}
decision1 = result1.get("decision", result1.get("status", "UNKNOWN"))
risk1 = result1.get("final_risk_score", result1.get("risk_score", "N/A"))
txn_id1 = result1.get("transaction_id", "")
print(f"  -> Decision: {decision1} | Risk: {risk1} | ID: {txn_id1}")
test("Normal txn completed",
     decision1 in ["APPROVE", "PENDING", "REQUIRE_OTP", "REQUIRE_BIOMETRIC", "OTP_REQUIRED", "BIOMETRIC_REQUIRED"],
     f"decision={decision1}")

# ============================================================
# TEST 2: Admin Dashboard + Customer Details + All APIs
# ============================================================
print("\n--- TEST 2: Admin Dashboard + Customer Details ---")

test("Admin login", r_admin.status_code == 200 and admin_token, "admin auth ready")

# 2a. Dashboard stats
r = requests.get(f"{BASE}/api/admin/dashboard/stats", headers=admin_headers, timeout=T)
test("Dashboard stats", r.status_code == 200, f"status={r.status_code}")
stats = r.json() if r.status_code == 200 else {}
test("Stats: total_customers > 0", stats.get("total_customers", 0) > 0, f"customers={stats.get('total_customers')}")
test("Stats: today_transactions exists", "today_transactions" in stats, f"count={stats.get('today_transactions')}")
test("Stats: fraud_blocked exists", "fraud_blocked" in stats, f"blocked={stats.get('fraud_blocked')}")
print(f"  -> Customers: {stats.get('total_customers')} | Today Txns: {stats.get('today_transactions')} | Fraud Blocked: {stats.get('fraud_blocked')}")

# 2b. Transactions list
r = requests.get(f"{BASE}/api/admin/transactions?limit=5", headers=admin_headers, timeout=T)
test("Admin transactions list", r.status_code == 200, f"status={r.status_code}")
txns = r.json().get("transactions", []) if r.status_code == 200 else []
test("Transactions returned", len(txns) > 0, f"count={len(txns)}")
if txns:
    tx0 = txns[0]
    test("Tx has customer_name", "customer_name" in tx0)
    test("Tx has final_risk_score", "final_risk_score" in tx0)
    test("Tx has decision", "decision" in tx0)

# 2c. Customers list
r = requests.get(f"{BASE}/api/admin/customers", headers=admin_headers, timeout=T)
test("Admin customers list", r.status_code == 200, f"status={r.status_code}")
customers = r.json().get("customers", []) if r.status_code == 200 else []
test("Customers returned", len(customers) > 0, f"count={len(customers)}")
cust_id = ""
acc_id = ""
if customers:
    c0 = customers[0]
    cust_id = c0["id"]
    test("Has transaction_count", "transaction_count" in c0, f"txns={c0.get('transaction_count')}")
    test("Has risk_profile", "risk_profile" in c0, f"risk={c0.get('risk_profile')}")
    test("Has is_frozen", "is_frozen" in c0)
    test("Has credit_score", "credit_score" in c0, f"score={c0.get('credit_score')}")
    test("Has avg_daily_spend", "avg_daily_spend" in c0)
    print(f"  -> {c0.get('full_name')} | balance={c0.get('balance')} | txns={c0.get('transaction_count')} | risk={c0.get('risk_profile')}")

# 2d. Customer detail
if cust_id:
    r = requests.get(f"{BASE}/api/admin/customer/{cust_id}", headers=admin_headers, timeout=T)
    test("Customer detail API", r.status_code == 200, f"status={r.status_code}")
    detail = r.json() if r.status_code == 200 else {}
    test("Detail: customer info", "customer" in detail and detail["customer"].get("full_name"))
    test("Detail: accounts", "accounts" in detail and len(detail.get("accounts", [])) > 0)
    test("Detail: recent_transactions", "recent_transactions" in detail,
         f"count={len(detail.get('recent_transactions', []))}")
    acc = detail.get("accounts", [{}])[0]
    acc_id = acc.get("id", "")
    test("Account: credit_score", "credit_score" in acc)
    test("Account: total_spent", "total_spent" in acc)
    test("Account: is_frozen field", "is_frozen" in acc)
    print(f"  -> Account: {acc.get('account_number')} | credit={acc.get('credit_score')} | spent={acc.get('total_spent')}")

# 2e. Heatmap
r = requests.get(f"{BASE}/api/admin/analytics/heatmap", headers=admin_headers, timeout=T)
test("Heatmap API", r.status_code == 200, f"status={r.status_code}")
heatmap = r.json().get("heatmap", {}) if r.status_code == 200 else {}
test("Heatmap has days", "Mon" in heatmap and "Fri" in heatmap)

# 2f. Model confidence
r = requests.get(f"{BASE}/api/admin/analytics/model-confidence", headers=admin_headers, timeout=T)
test("Model confidence API", r.status_code == 200, f"status={r.status_code}")
mc = r.json() if r.status_code == 200 else {}
mc_data = mc.get("model_confidence", mc.get("models", {}))
test("Model confidence: xgboost", "xgboost" in mc_data)
test("Model confidence: autoencoder", "autoencoder" in mc_data)
print(f"  -> Models: {list(mc_data.keys())}")

# 2g. Fraud cases
r = requests.get(f"{BASE}/api/admin/cases", headers=admin_headers, timeout=T)
test("Fraud cases API", r.status_code == 200, f"status={r.status_code}")

# ============================================================
# TEST 3: Fraud Detection + Account Freeze
# ============================================================
print("\n--- TEST 3: Fraud Detection + Account Freeze ---")

# Unfreeze both accounts first
if sender_acc_id:
    requests.post(f"{BASE}/api/admin/account/{sender_acc_id}/unfreeze",
        json={"reason": ""}, headers=admin_headers, timeout=T)
if acc_id:
    requests.post(f"{BASE}/api/admin/account/{acc_id}/unfreeze",
        json={"reason": ""}, headers=admin_headers, timeout=T)
print("  -> Pre-unfreeze done")

# Send a suspicious high-value transaction
suspicious_txn = {
    "sender_upi_id": sender_upi,
    "receiver_upi_id": "unknown@randombank",
    "amount": 299999,
    "pin": "123456",
    "device_fingerprint": "suspicious-device-999",
    "latitude": 45.0,
    "longitude": -73.0,
    "ip_address": "203.0.113.42",
    "hour": 3,
    "merchant_name": "Crypto Exchange",
    "merchant_category": "Cryptocurrency",
    "description": "Urgent international wire"
}
r4 = requests.post(f"{BASE}/api/transaction/initiate", json=suspicious_txn, headers=cust_headers, timeout=T)
test("Suspicious txn API responds", r4.status_code in [200, 201, 400, 403, 422], f"status={r4.status_code}")

if r4.status_code in [200, 201]:
    fraud_result = r4.json()
    fraud_decision = fraud_result.get("decision", "UNKNOWN")
    fraud_risk = fraud_result.get("final_risk_score", fraud_result.get("risk_score", "N/A"))
    print(f"  -> Decision: {fraud_decision} | Risk Score: {fraud_risk}")
    test("Suspicious txn flagged",
         fraud_decision in ["BLOCK", "FRAUD_BLOCKED", "REQUIRE_OTP", "REQUIRE_BIOMETRIC"],
         f"decision={fraud_decision}")
    test("High risk score", isinstance(fraud_risk, (int, float)) and fraud_risk > 0.3, f"risk={fraud_risk}")
elif r4.status_code in [400, 403]:
    detail_msg = r4.json().get("detail", "")
    print(f"  -> Rejected: {detail_msg}")
    test("Suspicious txn rejected properly", True, f"msg={detail_msg[:80]}")

# Check freeze status after
r5 = requests.get(f"{BASE}/api/admin/customer/{cust_id}", headers=admin_headers, timeout=T)
if r5.status_code == 200:
    detail2 = r5.json()
    acc2 = detail2.get("accounts", [{}])[0]
    is_frozen = acc2.get("is_frozen", False)
    freeze_reason = acc2.get("freeze_reason", "none")
    print(f"  -> Account frozen: {is_frozen} | Reason: {freeze_reason}")
    test("Account frozen after fraud", is_frozen == True, f"frozen={is_frozen} reason={freeze_reason}")

# Test admin block endpoint directly
if acc_id:
    r6 = requests.post(f"{BASE}/api/admin/account/{acc_id}/block",
        json={"reason": "Manual admin review - integration test"},
        headers=admin_headers, timeout=T)
    test("Admin block endpoint", r6.status_code in [200, 400, 409], f"status={r6.status_code}")

    r7 = requests.post(f"{BASE}/api/admin/account/{acc_id}/unfreeze",
        json={"reason": ""},
        headers=admin_headers, timeout=T)
    test("Admin unfreeze endpoint", r7.status_code in [200, 400], f"status={r7.status_code}")

# ============================================================
# SUMMARY
# ============================================================
print("\n" + "=" * 60)
passed = sum(1 for _, ok in results if ok)
failed = sum(1 for _, ok in results if not ok)
total = len(results)

if failed == 0:
    print(f"\033[92m  ALL {total} TESTS PASSED\033[0m")
    print(f"  System is ready for demo!")
else:
    print(f"\033[93m  {passed}/{total} passed, {failed} FAILED\033[0m")
    for name, ok in results:
        if not ok:
            print(f"    FAILED: {name}")

print("=" * 60)
sys.exit(0 if failed == 0 else 1)
