import json

with open("trained_models/metrics.json") as f:
    data = json.load(f)

with open("trained_models/model_config.json") as f:
    config = json.load(f)

prod_model = config["production_model"]
prod_acc = config["production_model_accuracy"]
threshold = config["decision_threshold"]

print()
print("=" * 70)
print("         PRODUCTION MODEL CONFIGURATION")
print("=" * 70)
print()
print("  Selected Model:     " + prod_model.upper())
print("  Accuracy:           " + str(round(prod_acc * 100, 2)) + "%")
print("  Decision Threshold: " + str(threshold))
print()
print("-" * 70)
print("  WHY CORE_FUSION?")
print("-" * 70)
print()
print("  Metric               Score       Rank")
print("  " + "-" * 50)

models = ["xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "core_fusion", "full_fusion"]
key_metrics = ["accuracy", "balanced_accuracy", "recall", "f1", "roc_auc", "pr_auc"]

for metric in key_metrics:
    scores = [(m, data[m][metric]) for m in models if metric in data[m]]
    scores.sort(key=lambda x: x[1], reverse=True)
    best = scores[0]
    rank = next(i + 1 for i, (m, _) in enumerate(scores) if m == "core_fusion")
    marker = " <-- BEST" if rank == 1 else ""
    print("  " + metric.ljust(20) + ("%.2f%%" % (best[1] * 100)).rjust(8) + "    #" + str(rank) + marker)

print()
print("=" * 70)
print("  STATUS: core_fusion is now the PRODUCTION MODEL")
print("=" * 70)
print()
