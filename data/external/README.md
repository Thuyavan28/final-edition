# External dataset adapters

The ZIP does **not** include PaySim or the Kaggle Credit Card Fraud CSV. The trained artifacts use `QuantumBank Synthetic Banking Dataset v3`, which combines 1,600 records from the uploaded MVP with 4,400 controlled business-rule scenarios.

To map an externally downloaded dataset:

```bash
python -m ml_pipeline.dataset_adapters paysim path/to/PS_20174392719_1491204439457_log.csv data/external/paysim_mapped.csv
python -m ml_pipeline.dataset_adapters kaggle path/to/creditcard.csv data/external/kaggle_creditcard_mapped.csv
```

This distinction is intentional: the report names the included dataset truthfully and provides reproducible adapters instead of claiming that proprietary or unbundled data was used.
