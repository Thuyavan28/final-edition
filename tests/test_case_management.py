from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_case_update_and_feedback_flow() -> None:
    scored = client.post("/api/score", json={
        "transaction_id": "CASE-FLOW-001", "amount": 250000, "avg_daily_spend": 2800,
        "trusted_device": False, "distance_km": 2900, "travel_time_hours": 1,
        "transactions_1h": 12, "transactions_10min": 8, "merchant_risk": 0.9,
        "pin_attempts": 5, "failed_attempts": 4, "otp_status": "FAILED",
    }).json()
    case_id = scored["case"]["case_id"]
    updated = client.patch(f"/api/cases/{case_id}", json={
        "investigator": "Analyst Janani", "status": "INVESTIGATING", "note": "Device and location evidence reviewed."
    })
    assert updated.status_code == 200
    assert updated.json()["investigator"] == "Analyst Janani"
    feedback = client.post("/api/feedback", json={
        "transaction_id": "CASE-FLOW-001", "label": "TRUE_POSITIVE", "analyst": "Analyst Janani", "notes": "Confirmed account takeover."
    })
    assert feedback.status_code == 200
    assert feedback.json()["queued_for_retraining"] is True
