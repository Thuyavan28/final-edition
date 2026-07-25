from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class BaselineService:
    peer_profiles_path: Path

    def __post_init__(self) -> None:
        profiles = json.loads(self.peer_profiles_path.read_text(encoding="utf-8"))
        self.profiles = {
            (item["age_group"], item["income_bracket"], item["account_type"]): item
            for item in profiles
        }
        self.global_average = sum(float(item["avg_daily_spend"]) for item in profiles) / max(len(profiles), 1)

    def resolve(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = payload.copy()
        cold_start = int(result.get("account_age_days", 365)) < 30 or result.get("avg_daily_spend") in (None, 0)
        key = (
            str(result.get("age_group", "26-35")),
            str(result.get("income_bracket", "MIDDLE")),
            str(result.get("account_type", "SAVINGS")),
        )
        profile = self.profiles.get(key)
        if cold_start:
            baseline = float(profile["avg_daily_spend"]) if profile else float(self.global_average)
            members = int(profile.get("members", 1)) if profile else 1
            result["avg_daily_spend"] = baseline
            result["cold_start_flag"] = 1
            result["peer_baseline_used"] = 1
            result["baseline_confidence"] = round(min(0.85, max(0.35, members / 25)), 3)
            result["baseline_source"] = "PEER_GROUP"
            result["peer_group"] = {"age_group": key[0], "income_bracket": key[1], "account_type": key[2], "members": members}
        else:
            result["cold_start_flag"] = 0
            result["peer_baseline_used"] = 0
            result["baseline_confidence"] = 1.0
            result["baseline_source"] = "CUSTOMER_HISTORY"
            result["peer_group"] = None
        return result
