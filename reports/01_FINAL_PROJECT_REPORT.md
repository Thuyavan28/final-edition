# Quantum Bank — Final Project Report

## 1. Problem statement

Banks must detect evolving fraud without creating excessive friction for genuine customers. Single-model systems often miss unseen anomalies, fail to identify linked fraud rings, provide weak explanations, and separate authentication from fraud decisions. Quantum Bank implements a measurable prototype that combines specialist models with deterministic banking policy.

## 2. Implemented solution

```text
Encrypted/API-validated transaction
        ↓
Cold-start baseline resolver
        ↓
Rule engine + feature engineering
        ↓
XGBoost + AutoEncoder + cached Graph AI + classical SVM
        ↓
Core stacking score
        ↓
Conditional quantum shadow validation
        ↓
Full stacking score when invoked
        ↓
Fraud-category classifier
        ↓
Adaptive security policy
        ↓
Approve / OTP / biometric / confirmation / block & freeze
        ↓
Asynchronous-ready report + case management + feedback
```

## 3. Main modules

- React/Vite security-operations dashboard.
- FastAPI backend with validated contracts and security middleware.
- XGBoost supervised fraud classifier.
- PyTorch AutoEncoder anomaly detector.
- NetworkX graph analytics using degree centrality, PageRank, approximate betweenness and community detection.
- Classical RBF-SVM benchmark.
- Four-qubit fidelity-kernel SVM simulator benchmark.
- Core and full logistic stacking meta-learners.
- Random Forest fraud-category classifier.
- Adaptive OTP, biometric, customer confirmation and freeze policy.
- SQLite investigation case management and audit log.
- Analyst TP/FP feedback queue.
- Population Stability Index drift monitoring.
- Optional Redis/Kafka/PostgreSQL scale-out profile.

## 4. Evaluation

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

## 5. Business impact demonstrated by the prototype

- Safe transactions can use a no-friction fast path.
- Medium-risk activity requests OTP instead of immediately blocking.
- High-risk activity requests biometric verification.
- Critical authentication or behaviour failures cause containment.
- Investigators receive a category, evidence list, timeline and case record.
- Feedback is retained for supervised retraining rather than disappearing in a dashboard.

## 6. Scientific honesty

The quantum benchmark runs on locally simulated statevectors. It does not prove quantum advantage. The graph model is structural/cached and is not presented as GraphSAGE or GAT. Compliance references describe design alignment and do not claim certification. External PaySim and Kaggle adapters are provided, but those datasets are not falsely claimed as bundled training data.
