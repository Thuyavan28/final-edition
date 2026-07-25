from __future__ import annotations

import numpy as np


def _ry(theta: float) -> np.ndarray:
    c, s = np.cos(theta / 2), np.sin(theta / 2)
    return np.array([[c, -s], [s, c]], dtype=np.complex128)


def _rz(theta: float) -> np.ndarray:
    return np.array([[np.exp(-0.5j * theta), 0], [0, np.exp(0.5j * theta)]], dtype=np.complex128)


def _apply_single(state: np.ndarray, gate: np.ndarray, qubit: int, qubits: int) -> np.ndarray:
    output = state.copy()
    step = 1 << qubit
    for base in range(0, 1 << qubits, step << 1):
        for offset in range(step):
            i0, i1 = base + offset, base + offset + step
            a0, a1 = state[i0], state[i1]
            output[i0] = gate[0, 0] * a0 + gate[0, 1] * a1
            output[i1] = gate[1, 0] * a0 + gate[1, 1] * a1
    return output


def _apply_cnot(state: np.ndarray, control: int, target: int, qubits: int) -> np.ndarray:
    output = state.copy()
    for index in range(1 << qubits):
        if ((index >> control) & 1) == 1 and ((index >> target) & 1) == 0:
            partner = index | (1 << target)
            output[index], output[partner] = state[partner], state[index]
    return output


def statevectors(values: np.ndarray) -> np.ndarray:
    rows = np.asarray(values, dtype=float)
    if rows.ndim != 2 or rows.shape[1] != 4:
        raise ValueError("Quantum kernel expects shape (n_samples, 4)")
    vectors = np.zeros((len(rows), 16), dtype=np.complex128)
    for row_index, row in enumerate(rows):
        state = np.zeros(16, dtype=np.complex128)
        state[0] = 1.0
        for qubit, angle in enumerate(row):
            state = _apply_single(state, _ry(float(angle)), qubit, 4)
            state = _apply_single(state, _rz(float(angle) / 2), qubit, 4)
        for control, target in ((0, 1), (1, 2), (2, 3), (3, 0)):
            state = _apply_cnot(state, control, target, 4)
        for qubit in range(4):
            interaction = float(row[qubit] * row[(qubit + 1) % 4] / np.pi)
            state = _apply_single(state, _rz(interaction), qubit, 4)
        vectors[row_index] = state / max(np.linalg.norm(state), 1e-12)
    return vectors


def fidelity_kernel(left_states: np.ndarray, right_states: np.ndarray | None = None) -> np.ndarray:
    right = left_states if right_states is None else right_states
    overlaps = left_states @ np.conjugate(right.T)
    return np.abs(overlaps) ** 2
