# Judge Questions and Defensible Answers

## Which dataset did you use?

The bundled model uses QuantumBank Synthetic Banking Dataset v3: 1,600 uploaded MVP records plus 4,400 controlled records derived from the supplied banking rules. PaySim and Kaggle adapters are included, but those CSVs are not bundled or falsely claimed as training inputs.

## How did you handle class imbalance?

Stratified splits, class-weighted classifiers, fraud-enriched SVM/quantum benchmark samples and threshold selection that penalises false positives. No OTP or biometric outcome is used as a training label shortcut.

## Why quantum?

To compare a four-feature quantum fidelity kernel with a classical RBF kernel on the same information. QSVC is only a shadow validator for ambiguous/high-value cases. The project does not claim quantum advantage.

## How is risk fusion calculated?

Two logistic stacking models learn from component probabilities. The core uses XGBoost, AutoEncoder, graph risk and rules. The full shadow model adds classical SVM and quantum scores. The UI exposes the normalised coefficient weights.

## Does the ensemble beat every model?

It produces the best F1 and low false-positive rate in this experiment, but it does not dominate every metric. High-recall SVM models accept more false positives, and XGBoost has a strong ranking AUC. The design is optimised for operational balance, not a misleading blanket claim.

## How do new customers work?

A peer-group baseline is selected by age group, income bracket and account type until enough personal history exists. The source and confidence are returned with every decision.

## Is Graph AI real?

Yes. The training pipeline computes degree centrality, PageRank, approximate betweenness and communities, then trains a graph-risk classifier. Features are precomputed to avoid live graph latency.

## Can investigators act on alerts?

Yes. Cases support assignment, notes, status updates, TP/FP labels and closure. Feedback is stored for retraining.

## Is the solution compliant?

It is designed around relevant control concepts, but it is not certified. The UI and report state that clearly.
