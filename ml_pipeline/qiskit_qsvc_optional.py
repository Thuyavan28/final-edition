"""Optional real Qiskit QSVC trainer.

The packaged project runs without Qiskit by using the tested NumPy statevector
fidelity-kernel SVM. Install `qiskit-machine-learning` and run this module to
produce a Qiskit QSVC benchmark with the same four features.
"""
from __future__ import annotations

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from ml_pipeline.features import QUANTUM_FEATURES, prepare_features


def train_qiskit_qsvc(csv_path: str, output_path: str, sample_size: int = 350) -> None:
    from qiskit.circuit.library import ZZFeatureMap
    from qiskit_machine_learning.algorithms import QSVC
    from qiskit_machine_learning.kernels import FidelityQuantumKernel

    data, _ = prepare_features(pd.read_csv(csv_path))
    fraud = data[data["is_fraud"] == 1]
    normal = data[data["is_fraud"] == 0].sample(
        min(sample_size - min(len(fraud), sample_size // 2), len(data[data["is_fraud"] == 0])),
        random_state=42,
    )
    sample = pd.concat([fraud.sample(min(len(fraud), sample_size // 2), random_state=42), normal]).sample(frac=1, random_state=42)
    scaler = MinMaxScaler(feature_range=(0, np.pi))
    x = scaler.fit_transform(sample[QUANTUM_FEATURES])
    feature_map = ZZFeatureMap(feature_dimension=4, reps=2, entanglement="linear")
    kernel = FidelityQuantumKernel(feature_map=feature_map)
    model = QSVC(quantum_kernel=kernel, probability=True, class_weight="balanced")
    model.fit(x, sample["is_fraud"].to_numpy())
    joblib.dump({"scaler": scaler, "model": model, "features": QUANTUM_FEATURES}, output_path)


if __name__ == "__main__":
    raise SystemExit("Import train_qiskit_qsvc(...) or call it from a project script.")
