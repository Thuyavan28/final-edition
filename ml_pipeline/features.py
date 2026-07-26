from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import networkx as nx
import numpy as np
import pandas as pd

BASE_FEATURES = [
    "amount", "avg_daily_spend", "hour", "new_device", "device_trust_score",
    "distance_km", "travel_time_hours", "transactions_10min", "transactions_1h",
    "amount_ratio", "merchant_risk", "failed_attempts", "pin_attempts", "account_age_days",
    "session_risk", "ip_risk", "cold_start_flag", "peer_baseline_used", "baseline_confidence",
]

DERIVED_FEATURES = [
    "amount_log", "distance_log", "night_transaction", "high_amount_flag",
    "very_high_amount_flag", "velocity_risk", "pin_risk", "impossible_travel",
    "device_risk", "behavioral_risk",
    "account_tenure_risk", "online_channel_risk", "transfer_channel_risk",
    "cashout_channel_risk", "merchant_category_risk",
]

GRAPH_FEATURES = [
    "user_transaction_count", "user_device_count", "user_merchant_count",
    "device_transaction_count", "device_user_count", "device_merchant_count",
    "merchant_transaction_count", "merchant_user_count", "merchant_device_count",
    "user_degree_centrality", "user_pagerank", "user_betweenness", "user_community_size",
    "device_degree_centrality", "device_pagerank", "device_betweenness", "device_community_size",
    "merchant_degree_centrality", "merchant_pagerank", "merchant_betweenness", "merchant_community_size",
    "shared_device_risk", "merchant_network_risk", "community_concentration_risk",
]

MODEL_FEATURES = BASE_FEATURES + DERIVED_FEATURES + GRAPH_FEATURES
AUTOENCODER_FEATURES = [
    "amount_ratio", "hour", "new_device", "device_trust_score", "distance_log",
    "transactions_10min", "transactions_1h", "merchant_risk", "failed_attempts",
    "session_risk", "ip_risk", "behavioral_risk",
]
GRAPH_MODEL_FEATURES = GRAPH_FEATURES + ["new_device", "merchant_risk", "distance_log", "transactions_1h"]
QUANTUM_FEATURES = ["amount_ratio", "distance_log", "velocity_risk", "merchant_risk"]


@dataclass
class GraphContext:
    user_stats: dict[str, dict[str, float]]
    device_stats: dict[str, dict[str, float]]
    merchant_stats: dict[str, dict[str, float]]
    defaults: dict[str, float]
    metadata: dict[str, Any]


def add_derived_features(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce").fillna(0.0)
    if "avg_daily_spend" not in data:
        data["avg_daily_spend"] = np.nan
    data["avg_daily_spend"] = pd.to_numeric(data["avg_daily_spend"], errors="coerce").replace(0, np.nan)
    inferred_average = data["amount"] / pd.to_numeric(data.get("amount_ratio", 1.0), errors="coerce").replace(0, np.nan)
    data["avg_daily_spend"] = data["avg_daily_spend"].fillna(inferred_average).fillna(2500.0).clip(lower=100.0)
    data["amount_ratio"] = (data["amount"] / data["avg_daily_spend"]).replace([np.inf, -np.inf], 0).fillna(0).clip(0, 200)

    numeric_defaults = {
        "hour": 12, "new_device": 0, "device_trust_score": 0.85, "distance_km": 0,
        "travel_time_hours": 24, "transactions_10min": 1, "transactions_1h": 2,
        "merchant_risk": 0.2, "failed_attempts": 0, "pin_attempts": 1,
        "account_age_days": 365, "session_risk": 0.1, "ip_risk": 0.1,
        "cold_start_flag": 0, "peer_baseline_used": 0, "baseline_confidence": 1.0,
    }
    for column, default in numeric_defaults.items():
        if column not in data:
            data[column] = default
        data[column] = pd.to_numeric(data[column], errors="coerce").fillna(default)

    for column in ("device_trust_score", "merchant_risk", "session_risk", "ip_risk", "baseline_confidence"):
        data[column] = data[column].clip(0, 1)
    data["amount_log"] = np.log1p(data["amount"].clip(lower=0))
    data["distance_log"] = np.log1p(data["distance_km"].clip(lower=0))
    data["night_transaction"] = ((data["hour"] <= 4) | (data["hour"] >= 23)).astype(int)
    data["high_amount_flag"] = (data["amount_ratio"] > 1.0).astype(int)
    data["very_high_amount_flag"] = ((data["amount_ratio"] >= 10) | (data["amount"] >= 100000)).astype(int)
    data["velocity_risk"] = np.clip(np.maximum((data["transactions_10min"] - 2) / 8, (data["transactions_1h"] - 5) / 15), 0, 1)
    data["pin_risk"] = np.clip(np.maximum(data["failed_attempts"] / 5, (data["pin_attempts"] - 1) / 5), 0, 1)
    minimum_plausible_hours = data["distance_km"] / 850.0
    data["impossible_travel"] = ((data["distance_km"] >= 500) & (data["travel_time_hours"] < minimum_plausible_hours.clip(lower=0.75))).astype(int)
    data["device_risk"] = np.clip(0.65 * data["new_device"] + 0.35 * (1 - data["device_trust_score"]), 0, 1)
    data["behavioral_risk"] = np.clip(
        0.30 * np.clip((data["amount_ratio"] - 1) / 10, 0, 1)
        + 0.20 * data["velocity_risk"] + 0.15 * data["pin_risk"]
        + 0.15 * data["device_risk"] + 0.10 * data["night_transaction"]
        + 0.10 * data["session_risk"], 0, 1,
    )

    # --- New enhanced features ---
    data["account_tenure_risk"] = np.clip(1.0 - data["account_age_days"] / 3650.0, 0, 1)

    txn_type = data.get("transaction_type", pd.Series("UNKNOWN", index=data.index)).astype(str).str.upper()
    merchant_cat = data.get("merchant_category", pd.Series("UNKNOWN", index=data.index)).astype(str).str.upper()

    data["online_channel_risk"] = txn_type.isin(["ONLINE", "INTERNET", "WIRE"]).astype(float)
    data["transfer_channel_risk"] = txn_type.isin(["TRANSFER", "DEBIT", "CASH_OUT"]).astype(float)
    data["cashout_channel_risk"] = txn_type.isin(["CASH_OUT", "CASH_IN", "CASH"]).astype(float)

    high_risk_cats = {"TRAVEL", "ELECTRONICS", "TRANSFER", "WIRE", "GAMBLING", "CRYPTO"}
    medium_risk_cats = {"RETAIL", "FOOD", "UTILITIES"}
    data["merchant_category_risk"] = np.where(
        merchant_cat.isin(high_risk_cats), 0.7,
        np.where(merchant_cat.isin(medium_risk_cats), 0.3, 0.2),
    ).astype(float)

    return data


def _build_relationship_graph(data: pd.DataFrame) -> tuple[nx.Graph, dict[str, int], int]:
    graph = nx.Graph()
    for row in data[["user_id", "device_id", "merchant_id"]].itertuples(index=False):
        user = f"user::{row.user_id}"
        device = f"device::{row.device_id}"
        merchant = f"merchant::{row.merchant_id}"
        for node, kind in ((user, "user"), (device, "device"), (merchant, "merchant")):
            graph.add_node(node, kind=kind)
        for left, right, edge_type in ((user, device, "USES"), (user, merchant, "PAYS"), (device, merchant, "SEEN_AT")):
            if graph.has_edge(left, right):
                graph[left][right]["weight"] += 1
            else:
                graph.add_edge(left, right, weight=1, edge_type=edge_type)
    communities: list[set[str]] = []
    if graph.number_of_nodes() > 0 and graph.number_of_edges() > 0:
        try:
            communities = list(nx.community.louvain_communities(graph, weight="weight", seed=42))
        except Exception:
            communities = list(nx.community.greedy_modularity_communities(graph, weight="weight"))
    community_sizes: dict[str, int] = {}
    for community in communities:
        size = len(community)
        for node in community:
            community_sizes[node] = size
    return graph, community_sizes, len(communities)


def build_graph_context(frame: pd.DataFrame) -> GraphContext:
    data = frame.copy()
    for column, prefix in (("user_id", "USR"), ("device_id", "DEV"), ("merchant_id", "MER")):
        if column not in data:
            data[column] = [f"{prefix}-UNKNOWN" for _ in range(len(data))]
        data[column] = data[column].fillna(f"{prefix}-UNKNOWN").astype(str)
    if "transaction_id" not in data:
        data["transaction_id"] = [f"TX-{i}" for i in range(len(data))]

    user_group = data.groupby("user_id").agg(
        user_transaction_count=("transaction_id", "count"), user_device_count=("device_id", "nunique"), user_merchant_count=("merchant_id", "nunique"),
    )
    device_group = data.groupby("device_id").agg(
        device_transaction_count=("transaction_id", "count"), device_user_count=("user_id", "nunique"), device_merchant_count=("merchant_id", "nunique"),
    )
    merchant_group = data.groupby("merchant_id").agg(
        merchant_transaction_count=("transaction_id", "count"), merchant_user_count=("user_id", "nunique"), merchant_device_count=("device_id", "nunique"),
    )

    graph, community_sizes, community_count = _build_relationship_graph(data)
    degree = nx.degree_centrality(graph) if graph.number_of_nodes() > 1 else {node: 0.0 for node in graph}
    pagerank = nx.pagerank(graph, weight="weight") if graph.number_of_nodes() else {}
    if graph.number_of_nodes() > 2:
        sample_k = min(80, graph.number_of_nodes())
        betweenness = nx.betweenness_centrality(graph, k=sample_k, normalized=True, weight=None, seed=42)
    else:
        betweenness = {node: 0.0 for node in graph}

    def enrich(group: pd.DataFrame, entity: str) -> pd.DataFrame:
        result = group.copy()
        result[f"{entity}_degree_centrality"] = [float(degree.get(f"{entity}::{index}", 0.0)) for index in result.index]
        result[f"{entity}_pagerank"] = [float(pagerank.get(f"{entity}::{index}", 0.0)) for index in result.index]
        result[f"{entity}_betweenness"] = [float(betweenness.get(f"{entity}::{index}", 0.0)) for index in result.index]
        result[f"{entity}_community_size"] = [float(community_sizes.get(f"{entity}::{index}", 1)) for index in result.index]
        return result

    user_group = enrich(user_group, "user")
    device_group = enrich(device_group, "device")
    merchant_group = enrich(merchant_group, "merchant")

    def as_nested(group: pd.DataFrame) -> dict[str, dict[str, float]]:
        return {str(index): {str(key): float(value) for key, value in row.items()} for index, row in group.to_dict(orient="index").items()}

    defaults: dict[str, float] = {}
    for group in (user_group, device_group, merchant_group):
        for column in group.columns:
            defaults[column] = float(group[column].median())
    defaults.update({"shared_device_risk": 0.0, "merchant_network_risk": 0.0, "community_concentration_risk": 0.0})
    metadata = {
        "nodes": graph.number_of_nodes(), "edges": graph.number_of_edges(), "communities": community_count,
        "algorithms": ["degree centrality", "PageRank", "approximate betweenness centrality", "Louvain/greedy community detection"],
    }
    return GraphContext(as_nested(user_group), as_nested(device_group), as_nested(merchant_group), defaults, metadata)


def add_graph_features(frame: pd.DataFrame, context: GraphContext | None = None) -> tuple[pd.DataFrame, GraphContext]:
    data = frame.copy()
    context = context or build_graph_context(data)
    for column, prefix in (("user_id", "USR"), ("device_id", "DEV"), ("merchant_id", "MER")):
        if column not in data:
            data[column] = f"{prefix}-UNKNOWN"
        data[column] = data[column].fillna(f"{prefix}-UNKNOWN").astype(str)

    def lookup(entity: str, key: str, column: str) -> float:
        mapping = getattr(context, f"{entity}_stats")
        return float(mapping.get(str(key), {}).get(column, context.defaults.get(column, 0.0)))

    user_columns = [column for column in GRAPH_FEATURES if column.startswith("user_") and column not in {"user_device_count", "user_merchant_count"}] + ["user_device_count", "user_merchant_count"]
    device_columns = [column for column in GRAPH_FEATURES if column.startswith("device_")]
    merchant_columns = [column for column in GRAPH_FEATURES if column.startswith("merchant_") and column != "merchant_network_risk"]
    for column in dict.fromkeys(user_columns):
        data[column] = [lookup("user", key, column) for key in data["user_id"]]
    for column in dict.fromkeys(device_columns):
        data[column] = [lookup("device", key, column) for key in data["device_id"]]
    for column in dict.fromkeys(merchant_columns):
        data[column] = [lookup("merchant", key, column) for key in data["merchant_id"]]

    data["shared_device_risk"] = np.clip((data["device_user_count"] - 1) / 8, 0, 1)
    data["merchant_network_risk"] = np.clip(
        0.40 * ((data["merchant_device_count"] - 1) / 40).clip(0, 1)
        + 0.30 * ((data["merchant_user_count"] - 1) / 80).clip(0, 1)
        + 0.20 * (data["merchant_pagerank"] / max(float(data["merchant_pagerank"].max()), 1e-9)).clip(0, 1)
        + 0.10 * (data["merchant_betweenness"] / max(float(data["merchant_betweenness"].max()), 1e-9)).clip(0, 1), 0, 1,
    )
    community_scale = max(float(context.defaults.get("device_community_size", 1.0)), 1.0)
    data["community_concentration_risk"] = np.clip(
        0.55 * data["shared_device_risk"]
        + 0.25 * np.clip((data["device_community_size"] - community_scale) / (community_scale * 3), 0, 1)
        + 0.20 * np.clip(data["device_betweenness"] * 50, 0, 1), 0, 1,
    )
    return data, context


def prepare_features(frame: pd.DataFrame, context: GraphContext | None = None) -> tuple[pd.DataFrame, GraphContext]:
    data = add_derived_features(frame)
    data, context = add_graph_features(data, context=context)
    for column in MODEL_FEATURES:
        if column not in data:
            data[column] = 0.0
    data[MODEL_FEATURES] = data[MODEL_FEATURES].replace([np.inf, -np.inf], 0).fillna(0).astype(float)
    return data, context


def graph_context_to_dict(context: GraphContext) -> dict[str, Any]:
    return {"user_stats": context.user_stats, "device_stats": context.device_stats, "merchant_stats": context.merchant_stats, "defaults": context.defaults, "metadata": context.metadata}


def graph_context_from_dict(payload: dict[str, Any]) -> GraphContext:
    return GraphContext(payload["user_stats"], payload["device_stats"], payload["merchant_stats"], payload["defaults"], payload.get("metadata", {}))
