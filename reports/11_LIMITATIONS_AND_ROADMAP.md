# Limitations and Roadmap

## Current limitations

- Synthetic/enriched dataset, not independently validated bank traffic.
- No production identity provider, real OTP gateway or biometric SDK.
- Local statevector quantum simulation, not quantum hardware.
- Structural graph classifier rather than a trained GNN such as GraphSAGE/GAT.
- SQLite demo persistence rather than production PostgreSQL deployment.
- No formal regulatory, PCI or penetration-test certification.
- Local latency benchmark rather than concurrency/load testing.

## Next validation gates

1. Benchmark on PaySim and Kaggle using the included adapters.
2. Calibrate thresholds on bank-specific loss functions and fraud prevalence.
3. Run temporal backtesting and adversarial scenario testing.
4. Add load tests for P95/P99 latency and failure recovery.
5. Replace demo SQLite with governed PostgreSQL and immutable audit storage.
6. Integrate real OTP/biometric providers through sandbox APIs.
7. Compare cached centrality features with GraphSAGE/GAT on a labelled relationship graph.
8. Add model registry approval, champion/challenger deployment and rollback.
9. Conduct privacy impact assessment, security review and regulatory mapping.
10. Evaluate ML-KEM/ML-DSA migration separately from quantum machine learning.
