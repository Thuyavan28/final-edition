from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from statistics import mean
from typing import Any


@dataclass
class TelemetryService:
    capacity: int = 500
    records: deque = field(default_factory=lambda: deque(maxlen=500))

    def record(self, timings: dict[str, float], decision: str, shadow_invoked: bool) -> None:
        self.records.append({"timings": timings, "decision": decision, "shadow_invoked": shadow_invoked})

    def summary(self) -> dict[str, Any]:
        if not self.records:
            return {"requests": 0, "average_decision_latency_ms": 0.0, "p95_decision_latency_ms": 0.0, "quantum_shadow_rate": 0.0}
        totals = sorted(float(item["timings"].get("decision_total_ms", 0)) for item in self.records)
        p95_index = max(0, min(len(totals) - 1, int(0.95 * len(totals)) - 1))
        return {
            "requests": len(self.records),
            "average_decision_latency_ms": round(mean(totals), 3),
            "p95_decision_latency_ms": round(totals[p95_index], 3),
            "quantum_shadow_rate": round(100 * mean(1 if item["shadow_invoked"] else 0 for item in self.records), 1),
        }
