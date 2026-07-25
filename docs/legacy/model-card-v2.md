# Model Card

## Intended use

Demonstration and academic evaluation of a multi-layer fraud prevention architecture. It is suitable for local development, hackathon judging, architecture discussion and controlled scenario testing.

## Not intended for

Real customer blocking, financial decisions, biometric identity verification, regulatory reporting or unsupervised production deployment.

## Component models

### XGBoost

Primary supervised classifier using 37 base, engineered and graph-context features. It achieved 91.87% PR-AUC and 86.81% recall on the included test split.

### AutoEncoder

A PyTorch feed-forward AutoEncoder trained only on genuine training records. Reconstruction error is normalised into a behavioural anomaly score. It is useful for unfamiliar patterns but is not sufficient as a standalone fraud decision.

### Graph AI

A supervised classifier over structural relationship features, including device-user concentration, merchant-device concentration and shared-device risk. It is graph-derived AI, not a graph neural network. GraphSAGE/GAT would require a temporal graph dataset and a framework such as PyTorch Geometric or DGL.

### Quantum kernel model

A four-qubit local statevector circuit maps four scaled features into quantum states. The kernel is state fidelity, `|<φ(x)|φ(y)>|²`, and an SVM is trained with the precomputed kernel. This is closer to a QSVC experiment than the uploaded logistic-regression circuit-feature model, but it remains a classical simulation and does not prove quantum advantage.

### Risk fusion

Logistic meta-classifier trained over XGBoost, AutoEncoder, graph, quantum and rule scores. The validation set chooses the operating threshold. Final policy can still override this score for failed authentication, impossible travel or severe velocity.

## Limitations

- Synthetic and enriched data does not represent real bank prevalence.
- Graph relationships are generated and partly simplified.
- Location risk uses distance and travel-time approximations.
- No fairness, demographic bias or jurisdictional compliance evaluation was performed.
- Model calibration should be repeated on real chronological data.
- The offline report generator is not a general-purpose LLM.
