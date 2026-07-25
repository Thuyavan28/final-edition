from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from typing import Any

from backend.app.db.database import Database


@dataclass
class CaseManagementService:
    database: Database

    def create_from_assessment(self, transaction_id: str, payload: dict[str, Any], assessment: dict[str, Any], report: dict[str, Any]) -> dict[str, Any] | None:
        if not assessment["actions"].get("create_fraud_case"):
            return None
        case_id = f"CASE-{uuid.uuid4().hex[:10].upper()}"
        now = self.database.now()
        fraud_type = str(assessment.get("fraud_type", "UNCLASSIFIED"))
        with self.database.connect() as connection:
            existing = connection.execute("SELECT * FROM fraud_cases WHERE transaction_id=? ORDER BY created_at DESC LIMIT 1", (transaction_id,)).fetchone()
            if existing:
                return self._case_dict(existing, connection)
            connection.execute(
                """INSERT INTO fraud_cases(case_id,transaction_id,created_at,updated_at,risk_level,fraud_score,fraud_type,status,investigator,analyst_label,summary,payload_json,evidence_json)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    case_id, transaction_id, now, now, assessment["risk_level"], float(assessment["risk_score"]), fraud_type,
                    "OPEN", None, "UNRESOLVED", report["summary"], json.dumps(payload), json.dumps(assessment["evidence"]),
                ),
            )
        self.database.audit("CASE_CREATED", "SYSTEM", case_id, {"transaction_id": transaction_id, "fraud_type": fraud_type})
        return self.get(case_id)

    def list(self, status: str | None = None) -> list[dict[str, Any]]:
        with self.database.connect() as connection:
            query = "SELECT * FROM fraud_cases"
            args: tuple = ()
            if status:
                query += " WHERE status=?"
                args = (status,)
            query += " ORDER BY updated_at DESC"
            rows = connection.execute(query, args).fetchall()
            return [self._case_dict(row, connection) for row in rows]

    def get(self, case_id: str) -> dict[str, Any] | None:
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM fraud_cases WHERE case_id=?", (case_id,)).fetchone()
            return self._case_dict(row, connection) if row else None

    def update(self, case_id: str, update: dict[str, Any], actor: str = "Analyst") -> dict[str, Any] | None:
        allowed = {key: value for key, value in update.items() if value is not None and key in {"investigator", "status", "analyst_label"}}
        with self.database.connect() as connection:
            row = connection.execute("SELECT * FROM fraud_cases WHERE case_id=?", (case_id,)).fetchone()
            if not row:
                return None
            for key, value in allowed.items():
                connection.execute(f"UPDATE fraud_cases SET {key}=?, updated_at=? WHERE case_id=?", (value, self.database.now(), case_id))
            note = update.get("note")
            if note:
                connection.execute(
                    "INSERT INTO case_notes(case_id,created_at,author,note) VALUES(?,?,?,?)",
                    (case_id, self.database.now(), actor, note),
                )
        self.database.audit("CASE_UPDATED", actor, case_id, update)
        return self.get(case_id)

    def add_feedback(self, transaction_id: str, label: str, analyst: str, notes: str) -> dict[str, Any]:
        with self.database.connect() as connection:
            connection.execute(
                "INSERT INTO analyst_feedback(transaction_id,created_at,analyst,label,notes) VALUES(?,?,?,?,?)",
                (transaction_id, self.database.now(), analyst, label, notes),
            )
            connection.execute(
                "UPDATE fraud_cases SET analyst_label=?, updated_at=? WHERE transaction_id=?",
                (label, self.database.now(), transaction_id),
            )
        self.database.audit("ANALYST_FEEDBACK", analyst, transaction_id, {"label": label, "notes": notes})
        return {"transaction_id": transaction_id, "label": label, "queued_for_retraining": True}

    def feedback_summary(self) -> dict[str, Any]:
        with self.database.connect() as connection:
            rows = connection.execute("SELECT label, COUNT(*) AS count FROM analyst_feedback GROUP BY label").fetchall()
            total = connection.execute("SELECT COUNT(*) AS count FROM analyst_feedback").fetchone()["count"]
        counts = {row["label"]: int(row["count"]) for row in rows}
        return {"total": int(total), "by_label": counts, "retraining_trigger": int(total) >= 50}

    @staticmethod
    def _case_dict(row: Any, connection: Any) -> dict[str, Any]:
        notes = connection.execute("SELECT created_at,author,note FROM case_notes WHERE case_id=? ORDER BY id", (row["case_id"],)).fetchall()
        return {
            "case_id": row["case_id"], "transaction_id": row["transaction_id"], "created_at": row["created_at"],
            "updated_at": row["updated_at"], "risk_level": row["risk_level"], "fraud_score": row["fraud_score"],
            "fraud_type": row["fraud_type"], "status": row["status"], "investigator": row["investigator"],
            "analyst_label": row["analyst_label"], "summary": row["summary"],
            "payload": json.loads(row["payload_json"]), "evidence": json.loads(row["evidence_json"]),
            "notes": [dict(item) for item in notes],
        }
