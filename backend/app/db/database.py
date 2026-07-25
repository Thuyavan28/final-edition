from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


class Database:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialise()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialise(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS fraud_cases (
                    case_id TEXT PRIMARY KEY,
                    transaction_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    fraud_score REAL NOT NULL,
                    fraud_type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'OPEN',
                    investigator TEXT,
                    analyst_label TEXT NOT NULL DEFAULT 'UNRESOLVED',
                    summary TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    evidence_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS case_notes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    case_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    author TEXT NOT NULL,
                    note TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS analyst_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    analyst TEXT NOT NULL,
                    label TEXT NOT NULL,
                    notes TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS audit_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    reference_id TEXT,
                    detail_json TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def audit(self, event_type: str, actor: str, reference_id: str | None, detail: dict) -> None:
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO audit_log(created_at,event_type,actor,reference_id,detail_json) VALUES(?,?,?,?,?)",
                (self.now(), event_type, actor, reference_id, json.dumps(detail)),
            )
