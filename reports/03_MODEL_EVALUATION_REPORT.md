# Model Evaluation Report

## Test-set results

| Model | Precision | Recall | F1 | PR-AUC | ROC-AUC | FPR |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost | 86.6% | 78.9% | 82.6% | 87.6% | 97.2% | 1.36% |
| AutoEncoder | 54.3% | 70.0% | 61.2% | 72.7% | 89.3% | 6.54% |
| Graph AI | 41.0% | 81.1% | 54.5% | 75.8% | 91.3% | 12.96% |
| Classical SVM | 48.3% | 92.2% | 63.4% | 67.8% | 93.2% | 10.99% |
| Quantum kernel | 43.7% | 88.9% | 58.6% | 57.0% | 93.2% | 12.72% |
| Rules | 91.4% | 71.1% | 80.0% | 82.8% | 94.9% | 0.74% |
| Core stacking | 95.9% | 77.8% | 85.9% | 87.6% | 96.1% | 0.37% |
| Shadow ensemble | 95.9% | 77.8% | 85.9% | 88.0% | 96.8% | 0.37% |

## Final confusion matrix

- True negatives: 807.
- False positives: 3.
- False negatives: 20.
- True positives: 70.

![Confusion matrix](assets/confusion_matrix.png)

## Interpretation

The final shadow ensemble records the strongest F1 among the included candidates while maintaining a low false-positive rate. It does not dominate every individual model on every metric: the high-recall SVM/quantum models deliberately flag more normal transactions, while XGBoost retains a slightly different ranking profile. The stacking design therefore optimises balanced operational utility rather than presenting a misleading universal-win claim.

![Model F1 comparison](assets/model_f1_comparison.png)

## Learned fusion

Method: **two-stage weighted stacking meta-learner**.

- Core order: xgboost, autoencoder, graph, rules.
- Full order: xgboost, autoencoder, graph, classical_svm, quantum, rules.
- Quantum shadow invocation on test: 23.4%.

![Fusion weights](assets/fusion_weights.png)

## Latency disclosure

- Local classical benchmark: 0.415 ms/transaction.
- Local full benchmark including quantum: 0.684 ms/transaction.
- Disclosure: Local single-process benchmark; not a production load test.

These are single-process local measurements, not production throughput claims.
