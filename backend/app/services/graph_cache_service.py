from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib


@dataclass
class GraphFeatureCache:
    context_path: Path

    def __post_init__(self) -> None:
        self.context = joblib.load(self.context_path)
        self.redis_url = os.getenv("REDIS_URL", "")
        self.redis = None
        self.backend = "IN_MEMORY_PRECOMPUTED"
        if self.redis_url:
            try:
                import redis  # optional
                self.redis = redis.from_url(self.redis_url, decode_responses=True, socket_connect_timeout=1)
                self.redis.ping()
                self.backend = "REDIS_PRECOMPUTED"
            except Exception:
                self.redis = None
                self.backend = "IN_MEMORY_PRECOMPUTED"

    def entity_features(self, entity_type: str, entity_id: str) -> dict[str, float]:
        cache_key = f"qbank:graph:{entity_type}:{entity_id}"
        if self.redis is not None:
            cached = self.redis.get(cache_key)
            if cached:
                return {key: float(value) for key, value in json.loads(cached).items()}
        mapping = self.context.get(f"{entity_type}_stats", {})
        values = mapping.get(str(entity_id), {})
        if self.redis is not None and values:
            self.redis.setex(cache_key, 3600, json.dumps(values))
        return {str(key): float(value) for key, value in values.items()}

    def status(self) -> dict[str, Any]:
        return {
            "backend": self.backend,
            "live_multi_hop_query": False,
            "design": "Graph features are precomputed asynchronously and fetched in constant time during scoring.",
            "metadata": self.context.get("metadata", {}),
            "entities": {
                "users": len(self.context.get("user_stats", {})),
                "devices": len(self.context.get("device_stats", {})),
                "merchants": len(self.context.get("merchant_stats", {})),
            },
        }
