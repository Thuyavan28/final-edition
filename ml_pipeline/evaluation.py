from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)


def metric_set(y_true: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    predictions = (scores >= threshold).astype(int)
    matrix = confusion_matrix(y_true, predictions, labels=[0, 1])
    tn, fp, fn, tp = (int(matrix[0, 0]), int(matrix[0, 1]), int(matrix[1, 0]), int(matrix[1, 1]))
    return {
        "accuracy": float(accuracy_score(y_true, predictions)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1": float(f1_score(y_true, predictions, zero_division=0)),
        "f2": float(fbeta_score(y_true, predictions, beta=2, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, scores)) if len(np.unique(y_true)) > 1 else 0.5,
        "pr_auc": float(average_precision_score(y_true, scores)),
        "false_positive_rate": float(fp / max(fp + tn, 1)),
        "false_negative_rate": float(fn / max(fn + tp, 1)),
        "specificity": float(tn / max(tn + fp, 1)),
        "matthews_corrcoef": float(matthews_corrcoef(y_true, predictions)),
        "brier_score": float(brier_score_loss(y_true, np.clip(scores, 0, 1))),
        "threshold": float(threshold),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def choose_threshold(y_true: np.ndarray, scores: np.ndarray) -> float:
    """Optimise for fraud recall while explicitly penalising false positives.

    Uses a composite utility that balances recall, F2 score, precision,
    and false positive rate to find the best operating point.
    """
    best_threshold = 0.5
    best_utility = -1.0
    for threshold in np.linspace(0.05, 0.95, 181):
        predictions = scores >= threshold
        recall = recall_score(y_true, predictions, zero_division=0)
        precision = precision_score(y_true, predictions, zero_division=0)
        f2 = fbeta_score(y_true, predictions, beta=2, zero_division=0)
        fpr = float(((predictions == 1) & (y_true == 0)).sum() / max((y_true == 0).sum(), 1))
        mcc = matthews_corrcoef(y_true, predictions.astype(int))
        utility = 0.35 * f2 + 0.25 * recall + 0.15 * precision - 0.15 * fpr + 0.10 * max(mcc, 0)
        if utility > best_utility:
            best_utility = utility
            best_threshold = float(threshold)
    return best_threshold
