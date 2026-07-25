from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from backend.app.core.config import SCORED_DATA_PATH


@dataclass
class DriftMonitoringService:
    baseline_path: Path

    def __post_init__(self) -> None:
        self.baseline = json.loads(self.baseline_path.read_text(encoding="utf-8"))

    @staticmethod
    def _psi(expected: np.ndarray, actual: np.ndarray) -> float:
        expected = np.clip(expected, 1e-6, None)
        actual = np.clip(actual, 1e-6, None)
        return float(np.sum((actual - expected) * np.log(actual / expected)))

    def report(self, recent_rows: int = 700) -> dict[str, Any]:
        data = pd.read_csv(SCORED_DATA_PATH).tail(recent_rows)
        features: list[dict[str, Any]] = []
        for feature, stats in self.baseline.items():
            if feature not in data:
                continue
            values = pd.to_numeric(data[feature], errors="coerce").dropna().to_numpy(float)
            edges = np.asarray(stats["bin_edges"], dtype=float)
            if len(values) == 0 or len(edges) < 3:
                continue
            counts, _ = np.histogram(values, bins=edges)
            actual = counts / max(counts.sum(), 1)
            expected = np.asarray(stats["bin_proportions"], dtype=float)
            size = min(len(actual), len(expected))
            psi = self._psi(expected[:size], actual[:size])
            status = "STABLE" if psi < 0.10 else "WATCH" if psi < 0.25 else "DRIFTED"
            features.append({"feature": feature, "psi": round(psi, 4), "status": status})
        max_psi = max((item["psi"] for item in features), default=0.0)
        overall = "STABLE" if max_psi < 0.10 else "WATCH" if max_psi < 0.25 else "RETRAIN_RECOMMENDED"
        return {
            "overall_status": overall,
            "max_psi": round(max_psi, 4),
            "features": sorted(features, key=lambda item: item["psi"], reverse=True),
            "method": "Population Stability Index against training distribution",
            "note": "This prototype monitors feature drift. Production retraining still requires analyst approval and validation gates.",
        }
