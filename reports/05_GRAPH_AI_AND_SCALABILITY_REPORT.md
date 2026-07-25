# Graph AI and Scalability Report

## Implemented graph methods

- Degree centrality.
- PageRank.
- Approximate betweenness centrality.
- Louvain community detection with greedy-modularity fallback.
- Shared-device concentration.
- Merchant-user/device concentration.
- Community concentration risk.

The graph is constructed from user-device, user-merchant and device-merchant relationships. Features are precomputed during training and stored in `trained_models/graph_context.joblib`.

## Live latency design

The payment path does not execute a live multi-hop graph traversal. It performs a constant-time lookup from the precomputed context. If `REDIS_URL` is configured, entity values are cached in Redis; otherwise the project uses the bundled in-memory context.

## Optional scale profile

`docker-compose.enterprise.yml` provides:

- Redis for graph and feature cache.
- Redpanda as a Kafka-compatible event stream.
- PostgreSQL for production-oriented persistence migration.

This profile is optional and is not required for the local hackathon demo.
