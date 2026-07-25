from __future__ import annotations

import json

from backend.app.core.config import MODEL_DIR, TEST_CASES_PATH
from backend.app.schemas.transaction import TransactionInput
from backend.app.services.business_rule_engine import BusinessRuleEngine
from backend.app.services.model_registry import ModelRegistry

registry = ModelRegistry(MODEL_DIR)
engine = BusinessRuleEngine(registry.config["risk_thresholds"])


def test_all_business_cases_match_expected_decision() -> None:
    cases = json.loads(TEST_CASES_PATH.read_text(encoding="utf-8"))
    for case in cases:
        payload = TransactionInput(**case["payload"]).model_dump()
        result = engine.evaluate(payload, registry.score(payload))
        assert result["decision"] == case["expected_decision"], case["name"]
