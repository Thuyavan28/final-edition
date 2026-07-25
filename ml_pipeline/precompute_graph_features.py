from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from ml_pipeline.features import build_graph_context, graph_context_to_dict

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "training_transactions.csv"
OUTPUT = ROOT / "trained_models" / "graph_context.joblib"


def main() -> None:
    data = pd.read_csv(DATA)
    context = build_graph_context(data)
    joblib.dump(graph_context_to_dict(context), OUTPUT)
    print(json.dumps({"output": str(OUTPUT), **context.metadata}, indent=2))


if __name__ == "__main__":
    main()
