from __future__ import annotations

import numpy as np
import pandas as pd


def rule_score(frame: pd.DataFrame) -> np.ndarray:
    data = frame
    amount_component = np.clip((data["amount_ratio"].to_numpy(float) - 1.0) / 15.0, 0, 1)
    very_high = data["very_high_amount_flag"].to_numpy(float)
    device = data["device_risk"].to_numpy(float)
    location = data["impossible_travel"].to_numpy(float)
    velocity = data["velocity_risk"].to_numpy(float)
    merchant = data["merchant_risk"].to_numpy(float)
    pin = data["pin_risk"].to_numpy(float)
    night = data["night_transaction"].to_numpy(float)
    session = np.maximum(data["session_risk"].to_numpy(float), data["ip_risk"].to_numpy(float))
    graph = np.maximum(data["shared_device_risk"].to_numpy(float), data["merchant_network_risk"].to_numpy(float))
    score = (
        0.14 * amount_component
        + 0.08 * very_high
        + 0.13 * device
        + 0.18 * location
        + 0.15 * velocity
        + 0.09 * merchant
        + 0.09 * pin
        + 0.04 * night
        + 0.05 * session
        + 0.05 * graph
    )
    severe = (
        (data["impossible_travel"].to_numpy(int) == 1)
        | (data["transactions_1h"].to_numpy(float) >= 15)
        | (data["failed_attempts"].to_numpy(float) >= 4)
    )
    return np.clip(score + severe.astype(float) * 0.12, 0, 1)
