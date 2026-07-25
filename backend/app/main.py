from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.routes import router
from backend.app.core.config import FRONTEND_ORIGINS
from backend.app.security.middleware import DemoRateLimitMiddleware, SecurityHeadersMiddleware

app = FastAPI(
    title="Quantum Bank — Ultimate Edition Fraud Prevention API",
    version="4.0.0",
    description="Measurable hybrid fraud prevention with rule-first decisions, classical AI, cached graph intelligence, quantum shadow validation, SHAP explainability, LLM investigation copilot, interactive attack simulation, and adaptive authentication.",
)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(DemoRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Quantum Bank Ultimate Edition API is running", "docs": "/docs", "version": "4.0.0"}


@app.get("/health")
def health() -> dict:
    return {"status": "healthy", "models": "loaded", "version": "4.0.0", "database": "ready"}
