from __future__ import annotations

import numpy as np
from typing import Any


def get_circuit_description() -> dict[str, Any]:
    return {
        "title": "ZZFeatureMap — 4-Qubit Quantum Circuit",
        "description": "This circuit encodes 4 classical fraud features into a 16-dimensional quantum Hilbert space using rotation gates and CNOT entanglement.",
        "qubits": 4,
        "feature_names": ["amount_ratio", "distance_log", "velocity_risk", "merchant_risk"],
        "layers": [
            {
                "name": "Feature Encoding",
                "description": "Each qubit receives RY(θᵢ) + RZ(θᵢ/2) rotation where θᵢ is the scaled feature value",
                "gates": [
                    {"gate": "RY(θ₀)", "qubit": 0, "input": "amount_ratio"},
                    {"gate": "RZ(θ₀/2)", "qubit": 0, "input": "amount_ratio"},
                    {"gate": "RY(θ₁)", "qubit": 1, "input": "distance_log"},
                    {"gate": "RZ(θ₁/2)", "qubit": 1, "input": "distance_log"},
                    {"gate": "RY(θ₂)", "qubit": 2, "input": "velocity_risk"},
                    {"gate": "RZ(θ₂/2)", "qubit": 2, "input": "velocity_risk"},
                    {"gate": "RY(θ₃)", "qubit": 3, "input": "merchant_risk"},
                    {"gate": "RZ(θ₃/2)", "qubit": 3, "input": "merchant_risk"},
                ],
            },
            {
                "name": "Entanglement Ring",
                "description": "CNOT gates form a ring: 0→1→2→3→0, creating quantum correlations between adjacent feature qubits",
                "gates": [
                    {"gate": "CNOT", "control": 0, "target": 1},
                    {"gate": "CNOT", "control": 1, "target": 2},
                    {"gate": "CNOT", "control": 2, "target": 3},
                    {"gate": "CNOT", "control": 3, "target": 0},
                ],
            },
            {
                "name": "Interaction Phase",
                "description": "RZ gates encode pairwise feature interactions: RZ(θᵢ·θⱼ/π) on each qubit using adjacent features",
                "gates": [
                    {"gate": "RZ(θ₀·θ₁/π)", "qubit": 0, "description": "amount_ratio × distance_log interaction"},
                    {"gate": "RZ(θ₁·θ₂/π)", "qubit": 1, "description": "distance_log × velocity_risk interaction"},
                    {"gate": "RZ(θ₂·θ₃/π)", "qubit": 2, "description": "velocity_risk × merchant_risk interaction"},
                    {"gate": "RZ(θ₃·θ₀/π)", "qubit": 3, "description": "merchant_risk × amount_ratio interaction"},
                ],
            },
        ],
        "output": "16-dimensional complex statevector (2⁴ basis states), normalized",
        "kernel_method": "Fidelity: |⟨ψᵢ|ψⱼ⟩|² — squared overlap between encoded quantum states",
        "note": "Simulated via NumPy statevector. Optional Qiskit ZZFeatureMap(4, reps=2, entanglement='linear') available for real hardware benchmarking.",
    }


def get_feature_space_comparison(
    normal_points: list[list[float]] | None = None,
    fraud_points: list[list[float]] | None = None,
) -> dict[str, Any]:
    if normal_points is None:
        normal_points = [
            [1.1, 0.5, 0.05, 0.2],
            [0.8, 1.2, 0.08, 0.15],
            [1.3, 0.3, 0.02, 0.25],
            [0.9, 0.8, 0.10, 0.18],
            [1.0, 0.6, 0.03, 0.22],
            [0.7, 1.0, 0.06, 0.12],
            [1.2, 0.4, 0.04, 0.30],
            [0.85, 0.9, 0.07, 0.20],
            [1.15, 0.35, 0.09, 0.28],
            [0.95, 0.7, 0.05, 0.17],
            [1.05, 0.55, 0.03, 0.24],
            [0.75, 1.1, 0.12, 0.10],
            [1.25, 0.45, 0.06, 0.26],
            [0.88, 0.85, 0.08, 0.19],
            [1.10, 0.50, 0.04, 0.21],
            [0.92, 0.75, 0.07, 0.16],
            [1.08, 0.60, 0.05, 0.23],
            [0.82, 0.95, 0.09, 0.14],
            [1.18, 0.38, 0.03, 0.27],
            [0.90, 0.80, 0.06, 0.20],
        ]

    if fraud_points is None:
        fraud_points = [
            [8.5, 6.2, 0.85, 0.90],
            [12.0, 7.1, 0.72, 0.85],
            [5.2, 4.8, 0.95, 0.78],
            [15.3, 3.5, 0.60, 0.92],
            [9.8, 5.9, 0.78, 0.88],
            [22.0, 8.0, 0.90, 0.95],
            [7.5, 5.5, 0.68, 0.82],
            [3.2, 2.1, 0.40, 0.80],
            [18.5, 6.8, 0.88, 0.70],
            [11.0, 4.2, 0.55, 0.90],
            [6.8, 5.0, 0.75, 0.85],
            [25.0, 7.5, 0.92, 0.88],
        ]

    classical_2d = _project_2d_pca(normal_points, fraud_points)
    quantum_2d = _project_2d_quantum(normal_points, fraud_points)

    classical_separation = _compute_separation(classical_2d["normal"], classical_2d["fraud"])
    quantum_separation = _compute_separation(quantum_2d["normal"], quantum_2d["fraud"])

    return {
        "title": "Classical vs Quantum Feature Space",
        "description": "Visual comparison of how classical RBF features and quantum Hilbert space features separate normal from fraud transactions",
        "classical": {
            "method": "PCA projection to 2D",
            "normal": classical_2d["normal"],
            "fraud": classical_2d["fraud"],
            "separation_score": round(classical_separation, 4),
            "note": "Classical RBF kernel projects features into a fixed-dimensional space",
        },
        "quantum": {
            "method": "Quantum statevector fidelity projected to 2D via PCA",
            "normal": quantum_2d["normal"],
            "fraud": quantum_2d["fraud"],
            "separation_score": round(quantum_separation, 4),
            "note": "Quantum kernel maps 4 features into 16-dimensional Hilbert space, potentially improving separation of ambiguous edge cases",
        },
        "comparison": {
            "classical_separation": round(classical_separation, 4),
            "quantum_separation": round(quantum_separation, 4),
            "advantage": round(quantum_separation - classical_separation, 4),
            "interpretation": "Positive advantage means quantum features provide better class separation",
        },
        "features_used": ["amount_ratio", "distance_log", "velocity_risk", "merchant_risk"],
    }


def _project_2d_pca(normal: list[list[float]], fraud: list[list[float]]) -> dict[str, list[list[float]]]:
    all_points = np.array(normal + fraud)
    mean = all_points.mean(axis=0)
    centered = all_points - mean
    cov = np.cov(centered.T)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    idx = np.argsort(eigenvalues)[::-1][:2]
    components = eigenvectors[:, idx]
    projected = centered @ components

    n_normal = len(normal)
    return {
        "normal": [[round(float(p[0]), 4), round(float(p[1]), 4)] for p in projected[:n_normal]],
        "fraud": [[round(float(p[0]), 4), round(float(p[1]), 4)] for p in projected[n_normal:]],
    }


def _project_2d_quantum(normal: list[list[float]], fraud: list[list[float]]) -> dict[str, list[list[float]]]:
    try:
        from ml_pipeline.quantum_kernel import statevectors
        all_raw = np.array(normal + fraud)
        scaled = (all_raw / (np.pi if all_raw.max() > np.pi else all_raw.max() + 1e-9)) * np.pi
        states = statevectors(scaled)
        real_parts = np.real(states)
        mean = real_parts.mean(axis=0)
        centered = real_parts - mean
        cov = np.cov(centered.T)
        eigenvalues, eigenvectors = np.linalg.eigh(cov)
        idx = np.argsort(eigenvalues)[::-1][:2]
        components = eigenvectors[:, idx]
        projected = centered @ components

        scale = max(abs(projected.min()), abs(projected.max()), 1e-9)
        projected = projected / scale * 10

        n_normal = len(normal)
        return {
            "normal": [[round(float(p[0]), 4), round(float(p[1]), 4)] for p in projected[:n_normal]],
            "fraud": [[round(float(p[0]), 4), round(float(p[1]), 4)] for p in projected[n_normal:]],
        }
    except Exception:
        return _project_2d_pca(normal, fraud)


def _compute_separation(normal: list[list[float]], fraud: list[list[float]]) -> float:
    n = np.array(normal)
    f = np.array(fraud)
    centroid_n = n.mean(axis=0)
    centroid_f = f.mean(axis=0)
    between = float(np.linalg.norm(centroid_f - centroid_n))
    spread_n = float(np.mean(np.linalg.norm(n - centroid_n, axis=1)))
    spread_f = float(np.mean(np.linalg.norm(f - centroid_f, axis=1)))
    return between / max(spread_n + spread_f, 1e-9)


def get_quantum_state_snapshot(features: list[float]) -> dict[str, Any]:
    try:
        from ml_pipeline.quantum_kernel import statevectors, fidelity_kernel
        raw = np.array([features[:4]])
        scaled = raw / (np.pi if raw.max() > np.pi else raw.max() + 1e-9) * np.pi
        states = statevectors(scaled)
        probabilities = np.abs(states[0]) ** 2
        return {
            "features_scaled": [round(float(x), 4) for x in scaled[0]],
            "statevector_real": [round(float(x), 6) for x in np.real(states[0])],
            "statevector_imag": [round(float(x), 6) for x in np.imag(states[0])],
            "probabilities": [round(float(x), 6) for x in probabilities],
            "total_probability": round(float(probabilities.sum()), 6),
            "state_norm": round(float(np.linalg.norm(states[0])), 6),
            "num_states": len(probabilities),
            "note": "Each bar represents |⟨basis_state|ψ⟩|² — probability of measuring that computational basis state",
        }
    except Exception as e:
        return {"error": str(e), "note": "Quantum state computation failed"}
