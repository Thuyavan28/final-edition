# Deployment and User Guide

## Windows quick start

```bat
setup.bat
run-all.bat
```

Open:

- Dashboard: `http://localhost:5173`
- API documentation: `http://localhost:8000/docs`

## Linux/macOS quick start

```bash
bash scripts/setup-linux.sh
bash scripts/run-backend.sh
bash scripts/run-frontend.sh
```

## Retrain

```bash
python -m ml_pipeline.train_models
```

## Precompute graph context

```bash
python -m ml_pipeline.precompute_graph_features
```

## Export analyst feedback

```bash
python scripts/export_feedback.py
```

## Optional Redis/Kafka/PostgreSQL profile

```bash
docker compose -f docker-compose.enterprise.yml up -d
```

Set `REDIS_URL=redis://localhost:6379/0` before starting the backend to use Redis for graph entity cache entries.
