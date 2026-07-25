# Dataset and Training Report

## Included dataset

- Name: **QuantumBank Synthetic Banking Dataset v3**.
- Basis: 1,600 uploaded MVP records plus controlled scenarios derived from the supplied business rules.
- Rows: 6,000.
- Fraud rows: 601.
- Fraud ratio: 10.02%.
- Training rows: 4,200.
- Validation rows: 900.
- Untouched test rows: 900.

## Class imbalance handling

stratified splits, class-weighted classifiers, fraud-enriched quantum/SVM samples; no OTP/biometric target leakage.

No OTP result, biometric result or customer confirmation is used as a classifier training feature. These are post-score identity signals, preventing target leakage.

## Cold-start handling

Customers with less than 30 days of account history, or without a personal spending baseline, use a median peer-group baseline based on age group, income bracket and account type. The response discloses whether the baseline came from customer history or a peer group and includes a confidence value.

## External benchmark support

The code includes schema adapters for:

- PaySim.
- Kaggle Credit Card Fraud.

The CSV files are not included. See `data/external/README.md` and `ml_pipeline/dataset_adapters.py`.

## Reproducibility

```bash
python -m ml_pipeline.train_models
pytest -q
```

The training script regenerates data, retrains every model, recreates metrics, feature importance, graph cache, peer profiles and drift baselines.
