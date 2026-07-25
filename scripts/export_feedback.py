from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
database = ROOT / "runtime" / "quantum_bank.db"
output = ROOT / "data" / "processed" / "analyst_feedback.csv"

if not database.exists():
    raise SystemExit("No runtime database found. Run the backend and label at least one case.")
connection = sqlite3.connect(database)
frame = pd.read_sql_query("SELECT * FROM analyst_feedback ORDER BY created_at", connection)
connection.close()
output.parent.mkdir(parents=True, exist_ok=True)
frame.to_csv(output, index=False)
print(f"Exported {len(frame)} feedback rows to {output}")
