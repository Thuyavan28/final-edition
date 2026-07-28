from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import FRONTEND_ORIGIN
from backend.routers import admin, auth, customer, investigation, transaction, transaction_detail, websocket


@asynccontextmanager
async def lifespan(app: FastAPI):
    import backend.models  # noqa: F401 – registers all models
    from backend.database import engine
    from backend.models.base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[STARTUP] Database tables ensured.")

    from backend.services.scoring_service import scoring_service
    print(f"[STARTUP] ML Models: {'LOADED' if not scoring_service.demo_mode else 'DEMO MODE'}")
    yield
    print("[SHUTDOWN] Quantum Bank API shutting down")


app = FastAPI(
    title="Quantum Bank — AI & Quantum Powered Fraud Detection",
    version="5.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    if duration_ms > 100:
        print(f"[SLOW] {request.method} {request.url.path} took {duration_ms}ms")
    return response


origins = [o.strip() for o in FRONTEND_ORIGIN.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router)
app.include_router(customer.router)
app.include_router(transaction.router)
app.include_router(admin.router)
app.include_router(investigation.router)
app.include_router(transaction_detail.router)
app.include_router(websocket.router)


@app.get("/api/health")
async def health():
    return {"status": "healthy", "service": "Quantum Bank API", "version": "5.0.0"}
