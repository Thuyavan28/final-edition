# Migration from the Uploaded MVP to Winning Edition v3

| Uploaded MVP | Winning Edition v3 |
|---|---|
| XGBoost + Isolation Forest | XGBoost + trained PyTorch AutoEncoder |
| NumPy circuit features + logistic regression | Fidelity-kernel SVM plus same-feature classical SVM benchmark |
| Quantum score on every transaction | Conditional quantum shadow validation |
| Generic graph risk label | Degree, PageRank, betweenness, community and concentration features |
| Fixed weighted score | Core and full trained stacking meta-learners |
| Fraud / normal output | Six fraud categories plus confidence |
| Existing-customer baseline only | Peer-group cold-start fallback |
| Static alerts | SQLite cases, assignment, notes, labels and closure |
| No analyst learning loop | TP/FP feedback and retraining queue |
| No drift evidence | PSI feature-drift monitoring |
| Dashboard-only demo | Judge-controlled full pipeline with stage timings |
| No compliance section | Security controls and explicit non-certification report |
| No final evidence package | Complete `reports/` folder and printable HTML report |
