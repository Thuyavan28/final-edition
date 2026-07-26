import json

with open("trained_models/metrics.json") as f:
    data = json.load(f)

models = ["xgboost", "autoencoder", "graph", "classical_svm", "quantum", "rules", "core_fusion", "full_fusion", "fusion"]
metrics = ["accuracy", "balanced_accuracy", "precision", "recall", "f1", "f2", "roc_auc", "pr_auc", "false_positive_rate", "false_negative_rate", "specificity"]

print("=" * 140)
print("                                          QUANTUM BANK - FRAUD DETECTION MODEL PERFORMANCE")
print("=" * 140)

header = f"{'Metric':<22}"
for m in models:
    header += f"{m:>14}"
print(header)
print("-" * 140)

for metric in metrics:
    row = f"{metric:<22}"
    vals = []
    best_val = None
    best_model = None
    lower_is_better = metric in ["false_positive_rate", "false_negative_rate"]
    for m in models:
        if metric in data[m]:
            v = data[m][metric]
            vals.append((m, v))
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
    for m, v in vals:
        marker = " *" if m == best_model else "  "
        row += f"{v*100:>11.2f}%{marker}"
    print(row)

print("-" * 140)
print("* = Best in category")
print("=" * 140)

print("\n")
print("=" * 140)
print("                              OLD MODEL vs NEW MODEL (FUSION) COMPARISON")
print("=" * 140)

comp = data["previous_model_comparison"]["fusion_old_vs_new"]
print(f"{'Metric':<25} {'Old Model':>14} {'New Model':>14} {'Delta':>14} {'Better':>12}")
print("-" * 140)

old_wins = 0
new_wins = 0

for metric in metrics:
    if metric in comp:
        old_val = comp[metric]["old"]
        new_val = comp[metric]["new"]
        delta = comp[metric]["delta"]
        lower_is_better = metric in ["false_positive_rate", "false_negative_rate"]

        if lower_is_better:
            better = "New" if new_val < old_val else "Old"
        else:
            better = "New" if new_val > old_val else "Old"

        if better == "Old":
            old_wins += 1
        else:
            new_wins += 1

        sign = "+" if delta >= 0 else ""
        print(f"{metric:<25} {old_val*100:>12.2f}%  {new_val*100:>12.2f}%  {sign}{delta*100:>11.2f}%  {better:>10}")

print("-" * 140)
print(f"\n  OLD MODEL WINS: {old_wins} metrics")
print(f"  NEW MODEL WINS: {new_wins} metrics")
print("=" * 140)
