import requests

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/api/auth/admin/login", json={"email": "admin@quantumbank.com", "password": "admin123"})
print("Login:", r.status_code)
if r.status_code != 200:
    print(r.text[:300])
    exit(1)

token = r.json().get("access_token", "")
headers = {"Authorization": f"Bearer {token}"}

r2 = requests.get(f"{BASE}/api/admin/dashboard/stats", headers=headers)
print("Stats:", r2.status_code)
if r2.status_code == 200:
    for k, v in r2.json().items():
        print(f"  {k}: {v}")

r3 = requests.get(f"{BASE}/api/admin/customers", headers=headers)
print("\nCustomers:", r3.status_code)
if r3.status_code == 200:
    data = r3.json()
    print(f"  Count: {len(data.get('customers', []))}")
    for c in data.get("customers", [])[:2]:
        print(f"  {c['full_name']} | balance={c['balance']} | txns={c['transaction_count']} | frozen={c['is_frozen']}")

r4 = requests.get(f"{BASE}/api/admin/analytics/heatmap", headers=headers)
print("\nHeatmap:", r4.status_code)
if r4.status_code == 200:
    hm = r4.json().get("heatmap", {})
    print(f"  Days: {list(hm.keys())[:3]}")

r5 = requests.get(f"{BASE}/api/admin/analytics/model-confidence", headers=headers)
print("\nModel Conf:", r5.status_code)
if r5.status_code == 200:
    mc = r5.json()
    for k in list(mc.keys())[:3]:
        print(f"  {k}: {mc[k]}")

r6 = requests.get(f"{BASE}/api/admin/analytics/trends", headers=headers)
print("\nTrends:", r6.status_code)
if r6.status_code == 200:
    t = r6.json()
    print(f"  Keys: {list(t.keys())[:5]}")
