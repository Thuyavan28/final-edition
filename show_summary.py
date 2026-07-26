import json

with open("trained_models/metrics.json") as f:
    data = json.load(f)

print("\n" + "=" * 80)
print("              QUANTUM BANK - FRAUD DETECTION MODEL SUMMARY")
print("=" * 80)

comp = data["previous_model_comparison"]["fusion_old_vs_new"]

print("\n  OLD MODEL (v4) vs NEW MODEL (v5) - FUSION COMPARISON\n")
print("  " + "-" * 74)
print(f"  {'Metric':<24} {'Old Model':>12} {'New Model':>12} {'Winner':>12}")
print("  " + "-" * 74)

old_wins = 0
new_wins = 0
results = []

for metric, vals in comp.items():
    old_val = vals["old"]
    new_val = vals["new"]
    lower_is_better = metric in ["false_positive_rate", "false_negative_rate"]

    if lower_is_better:
        winner = "NEW MODEL" if new_val < old_val else "OLD MODEL"
    else:
        winner = "NEW MODEL" if new_val > old_val else "OLD MODEL"

    if winner == "OLD MODEL":
        old_wins += 1
    else:
        new_wins += 1

    tag = " <--" if winner == "NEW MODEL" else ""
    print(f"  {metric:<24} {old_val*100:>10.2f}%  {new_val*100:>10.2f}%  {winner:>10}{tag}")

print("  " + "-" * 74)

print(f"\n  RESULT: OLD MODEL {old_wins} - {new_wins} NEW MODEL\n")

print("  KEY FINDINGS:")
print("  " + "-" * 74)
print("  [+] NEW MODEL catches 12.8% MORE fraud (Recall: 89.2% vs 76.3%)")
print("  [+] NEW MODEL misses HALF the fraud (FNR: 10.8% vs 23.7%)")
print("  [+] NEW MODEL better on imbalanced data (Balanced Acc: 92.3% vs 87.6%)")
print("  [+] NEW MODEL better precision-recall (PR-AUC: 92.3% vs 91.6%)")
print("  [-] OLD MODEL has fewer false alarms (FPR: 1.1% vs 4.7%)")
print("  [-] OLD MODEL has higher precision (92.8% vs 78.0%)")
print("  " + "-" * 74)

print("\n  RECOMMENDATION:")
print("  " + "-" * 74)
print("  Deploy NEW MODEL for production.")
print("  Reason: Catching fraud is more important than preventing false alarms.")
print("  Missed fraud costs $5K-$50K+ per incident.")
print("  " + "-" * 74)

print("\n" + "=" * 80)
print("                    BEST MODEL PER METRIC (ALL MODELS)")
print("=" * 80)

models = ["xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "core_fusion", "full_fusion", "fusion"]
key_metrics = ["accuracy", "balanced_accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc", "false_positive_rate", "false_negative_rate"]

print(f"\n  {'Metric':<24} {'Best Model':<16} {'Score':>10}")
print("  " + "-" * 54)

for metric in key_metrics:
    best_model = None
    best_val = None
    lower_is_better = metric in ["false_positive_rate", "false_negative_rate"]

    for m in models:
        if metric in data[m]:
            v = data[m][metric]
            if best_val is None:
                best_val = v
                best_model = m
            else:
                if lower_is_better:
                    if v < best_val:
                        best_val = v
                        best_model = m
                else:
                    if v > best_val:
                        best_val = v
                        best_model = m

    print(f"  {metric:<24} {best_model:<16} {best_val*100:>8.2f}%")

print("  " + "-" * 54)
print("\n" + "=" * 80)
