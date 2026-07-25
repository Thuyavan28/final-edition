from __future__ import annotations

import hashlib
from typing import Any


class DeviceFingerprintService:
    """Creates a stable non-reversible device identifier from demo metadata.

    Production systems should use a consented, governed device-intelligence SDK;
    this local hash demonstrates the data flow without storing raw secrets.
    """

    @staticmethod
    def enrich(payload: dict[str, Any]) -> dict[str, Any]:
        result = payload.copy()
        raw = "|".join(
            str(result.get(key, ""))
            for key in ("browser_fingerprint", "operating_system", "timezone", "screen_resolution")
        )
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        result["device_fingerprint_hash"] = digest
        if result.get("device_id") in {None, "", "DEV-LIVE"}:
            result["device_id"] = f"DEV-{digest[:12].upper()}"
        return result
