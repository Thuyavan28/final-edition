from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["models"] == "loaded"
    assert response.json()["version"] == "3.0.0"


def test_normal_transaction_is_approved() -> None:
    response = client.post("/api/score", json={
        "transaction_id": "TEST-NORMAL-001", "amount": 500, "avg_daily_spend": 2800,
        "hour": 14, "trusted_device": True, "distance_km": 2,
        "transactions_10min": 1, "transactions_1h": 2, "merchant_risk": 0.1, "pin_attempts": 1,
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "APPROVE"
    assert payload["baseline"]["source"] == "CUSTOMER_HISTORY"
    assert "pipeline_timings_ms" in payload


def test_cold_start_uses_peer_group_baseline() -> None:
    response = client.post("/api/score", json={
        "transaction_id": "TEST-COLD-001", "amount": 800, "avg_daily_spend": None,
        "account_age_days": 5, "age_group": "18-25", "income_bracket": "LOW", "account_type": "SAVINGS",
        "trusted_device": True, "distance_km": 1, "transactions_1h": 1,
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["baseline"]["source"] == "PEER_GROUP"
    assert payload["baseline"]["avg_daily_spend"] > 0


def test_critical_attack_creates_case() -> None:
    response = client.post("/api/score", json={
        "transaction_id": "TEST-ATTACK-001", "amount": 250000, "avg_daily_spend": 2800,
        "hour": 2, "trusted_device": False, "distance_km": 2900, "travel_time_hours": 1,
        "transactions_10min": 8, "transactions_1h": 12, "merchant_risk": 0.9,
        "failed_attempts": 4, "pin_attempts": 5, "session_risk": 0.95, "ip_risk": 0.95,
        "otp_status": "FAILED", "biometric_status": "FAILED",
    })
    assert response.status_code == 200
    payload = response.json()
    assert payload["decision"] == "BLOCK_AND_FREEZE"
    assert payload["case"] is not None
    assert payload["fraud_type"] != "NO_FRAUD_PATTERN"


def test_model_architecture_discloses_limits_and_shadow_design() -> None:
    response = client.get("/api/model/architecture")
    assert response.status_code == 200
    payload = response.json()
    assert payload["version"] == "3.0.0-winning-edition"
    assert any("no quantum hardware" in item.lower() for item in payload["technical_limits"])
    assert payload["graph_cache"]["live_multi_hop_query"] is False
    assert payload["fusion"]["method"] == "two-stage weighted stacking meta-learner"


def test_monitoring_and_compliance_endpoints() -> None:
    assert client.get("/api/monitoring/drift").status_code == 200
    compliance = client.get("/api/security/compliance")
    assert compliance.status_code == 200
    assert compliance.json()["status"] == "DESIGN_ALIGNMENT_NOT_CERTIFICATION"
