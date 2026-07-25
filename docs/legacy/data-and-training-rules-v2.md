# Data and Training Rules

## Source data

The uploaded dataset contains 1,600 records with eight predictive fields and a fraud label. All 1,600 rows are preserved in `data/raw/original_transactions.csv` and included in the enhanced corpus with `data_source=uploaded_existing_dataset`.

## Controlled augmentation

The pipeline creates 4,400 additional records from these scenario families:

- Normal behaviour.
- Genuine high-value purchase.
- Genuine customer using a new device.
- High-risk merchant.
- Repeated small or rapid velocity fraud.
- Account takeover with failed PIN/OTP/biometric signals.
- Impossible travel.
- Shared-device fraud ring.
- Large night-time transaction.

The generated rows include customer, device and merchant identifiers so relationship features can be computed.

## Label policy

Fraud labels are generated probabilistically by scenario. Genuine high-value and verified new-device cases remain mostly non-fraudulent. Account takeover, impossible travel, fraud-ring and severe velocity cases have higher fraud probability. This avoids a simplistic rule where every unusual transaction is automatically labelled fraud.

## Train/validation/test split

The split is source-aware and stratified by source plus fraud label:

- 70% training.
- 15% validation.
- 15% untouched testing.

The validation set trains the risk-fusion model and selects its decision threshold. The test set is used only for the final report.

## Leakage prevention

OTP status, biometric status and customer confirmation are stored for scenario testing but excluded from model features. These outcomes are evaluated only by the post-score authentication engine.

## Reproducibility

The default random seed is 42. Running `python -m ml_pipeline.train_models` regenerates the dataset, trains every model, writes metrics, saves feature importance and rebuilds `scored_transactions.csv`.
