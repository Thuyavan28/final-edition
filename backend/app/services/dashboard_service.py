from __future__ import annotations

from typing import Any

import pandas as pd

from backend.app.core.config import SCORED_DATA_PATH


class DashboardService:
    def __init__(self, metrics: dict[str, Any]):
        self.metrics = metrics

    @staticmethod
    def _load() -> pd.DataFrame:
        data = pd.read_csv(SCORED_DATA_PATH)
        data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True)
        return data

    def dashboard(self, runtime_telemetry: dict[str, Any] | None = None, feedback: dict[str, Any] | None = None) -> dict[str, Any]:
        data = self._load()
        risk_counts = data["risk_level"].value_counts().to_dict()
        fraud_detected = int(((data["risk_level"].isin(["HIGH", "CRITICAL"])) & (data["is_fraud"] == 1)).sum())
        total_fraud = max(int(data["is_fraud"].sum()), 1)
        protected = data[(data["risk_level"].isin(["HIGH", "CRITICAL"])) & (data["is_fraud"] == 1)]
        amount_protected = float(protected["amount"].sum())
        recent = data[data["timestamp"] >= data["timestamp"].max() - pd.Timedelta(hours=24)].copy()
        recent["hour_bucket"] = recent["timestamp"].dt.floor("h")
        grouped = recent.groupby("hour_bucket", as_index=False).agg(
            total=("transaction_id", "count"), fraudulent=("is_fraud", "sum"),
            flagged=("risk_level", lambda values: int(values.isin(["HIGH", "CRITICAL"]).sum())),
        )
        alerts = data[data["risk_level"].isin(["HIGH", "CRITICAL"])].sort_values("timestamp", ascending=False).head(8)
        model_order = [
            ("xgboost", "XGBoost"), ("autoencoder", "AutoEncoder"), ("graph", "Graph AI"),
            ("classical_svm", "Classical SVM"), ("quantum", "Quantum kernel"),
            ("core_fusion", "Core stacking"), ("shadow_fusion", "Shadow ensemble"),
        ]
        performance = []
        for key, label in model_order:
            item = self.metrics.get(key)
            if not item:
                continue
            performance.append({
                "key": key, "name": label, "precision": round(item["precision"] * 100, 1),
                "recall": round(item["recall"] * 100, 1), "f1": round(item["f1"] * 100, 1),
                "pr_auc": round(item["pr_auc"] * 100, 1), "roc_auc": round(item["roc_auc"] * 100, 1),
                "false_positive_rate": round(item["false_positive_rate"] * 100, 2),
            })
        fraud_types = (
            data.loc[data["is_fraud"] == 1, "fraud_type"].value_counts().head(6).rename_axis("name").reset_index(name="value").to_dict(orient="records")
            if "fraud_type" in data else []
        )
        final_metrics = self.metrics["shadow_fusion"]
        runtime_telemetry = runtime_telemetry or {}
        return {
            "summary": {
                "total_transactions": len(data), "fraud_detected": fraud_detected,
                "prevention_rate": round(100 * fraud_detected / total_fraud, 1),
                "amount_protected": round(amount_protected, 2), "model_version": "3.0.0",
                "precision": round(final_metrics["precision"] * 100, 1),
                "recall": round(final_metrics["recall"] * 100, 1),
                "f1": round(final_metrics["f1"] * 100, 1),
                "false_positive_rate": round(final_metrics["false_positive_rate"] * 100, 2),
                "average_latency_ms": runtime_telemetry.get("average_decision_latency_ms", self.metrics["latency"]["measured_local_classical_ms_per_transaction"]),
                "feedback_items": (feedback or {}).get("total", 0),
            },
            "risk_distribution": [{"name": level.title(), "value": int(risk_counts.get(level, 0))} for level in ("NORMAL", "MEDIUM", "HIGH", "CRITICAL")],
            "fraud_types": fraud_types,
            "trend": [{"time": row.hour_bucket.strftime("%H:%M"), "total": int(row.total), "fraudulent": int(row.fraudulent), "flagged": int(row.flagged)} for row in grouped.itertuples()],
            "recent_alerts": [{
                "transaction_id": row.transaction_id, "amount": round(float(row.amount), 2),
                "risk_level": row.risk_level, "fraud_score": round(float(row.fraud_score), 4),
                "fraud_type": getattr(row, "predicted_fraud_type", "UNCLASSIFIED"),
                "scenario": row.scenario, "time": row.timestamp.strftime("%d %b, %H:%M"),
            } for row in alerts.itertuples()],
            "model_performance": performance,
            "fusion": self.metrics["fusion_design"],
            "runtime_telemetry": runtime_telemetry,
            "metrics": self.metrics,
        }

    def transactions(self, limit: int, risk: str | None, search: str | None) -> list[dict[str, Any]]:
        data = self._load()
        if risk:
            data = data[data["risk_level"] == risk.upper()]
        if search:
            query = search.lower()
            data = data[
                data["transaction_id"].astype(str).str.lower().str.contains(query)
                | data["user_id"].astype(str).str.lower().str.contains(query)
                | data["scenario"].astype(str).str.lower().str.contains(query)
                | data.get("predicted_fraud_type", pd.Series("", index=data.index)).astype(str).str.lower().str.contains(query)
            ]
        columns = ["transaction_id", "user_id", "timestamp", "transaction_type", "amount", "fraud_score", "risk_level", "decision", "scenario", "predicted_fraud_type", "quantum_shadow_invoked"]
        columns = [column for column in columns if column in data]
        records = data.sort_values("timestamp", ascending=False).head(limit)[columns].to_dict(orient="records")
        for item in records:
            item["timestamp"] = pd.Timestamp(item["timestamp"]).isoformat()
            item["amount"] = round(float(item["amount"]), 2)
            item["fraud_score"] = round(float(item["fraud_score"]), 4)
        return records

    def graph_network(self, limit: int = 35) -> dict[str, Any]:
        data = self._load().sort_values("fraud_score", ascending=False).head(limit)
        nodes: dict[str, dict[str, Any]] = {}
        edges: list[dict[str, str]] = []
        for row in data.itertuples():
            for node_id, kind in ((row.user_id, "user"), (row.device_id, "device"), (row.merchant_id, "merchant")):
                nodes[str(node_id)] = {"id": str(node_id), "type": kind}
            edges.append({"source": str(row.user_id), "target": str(row.device_id), "type": "USES"})
            edges.append({"source": str(row.user_id), "target": str(row.merchant_id), "type": "PAYS"})
        return {
            "nodes": list(nodes.values()), "edges": edges,
            "algorithms": ["degree centrality", "shared-device concentration", "merchant-user concentration", "community-ready graph export"],
            "note": "Inference uses precomputed graph features from the cache; this visualisation is not queried synchronously during payment authorisation.",
        }
