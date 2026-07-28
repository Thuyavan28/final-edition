from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.security import get_current_admin
from backend.database import get_db
from backend.models.fraud_case import AdminUser, FraudCase, Investigation

router = APIRouter(prefix="/api/admin/investigation", tags=["investigation"])


class InvestigationCreateRequest(BaseModel):
    case_id: uuid.UUID
    findings: str = ""
    evidence_notes: str = ""
    risk_assessment: str = "MEDIUM"
    recommended_action: str = "HOLD"


class InvestigationUpdateRequest(BaseModel):
    status: str | None = None
    findings: str | None = None
    evidence_notes: str | None = None
    risk_assessment: str | None = None
    recommended_action: str | None = None
    resolution: str | None = None


@router.post("")
async def create_investigation(
    req: InvestigationCreateRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    case_result = await db.execute(select(FraudCase).where(FraudCase.id == req.case_id))
    case = case_result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    case.status = "INVESTIGATING"

    investigation = Investigation(
        case_id=req.case_id,
        admin_id=admin.id,
        status="OPEN",
        findings=req.findings,
        evidence_notes=req.evidence_notes,
        risk_assessment=req.risk_assessment,
        recommended_action=req.recommended_action,
    )
    db.add(investigation)
    await db.commit()
    await db.refresh(investigation)

    return {
        "id": str(investigation.id),
        "case_id": str(investigation.case_id),
        "status": investigation.status,
        "created_at": str(investigation.created_at),
    }


@router.get("/list")
async def list_investigations(
    status: str = "all",
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(Investigation).options(
        selectinload(Investigation.case).selectinload(FraudCase.customer)
    ).order_by(Investigation.created_at.desc())

    if status and status != "all":
        query = query.where(Investigation.status == status)

    result = await db.execute(query.limit(50))
    investigations = result.scalars().unique().all()

    return {
        "investigations": [
            {
                "id": str(inv.id),
                "case_number": inv.case.case_number if inv.case else "Unknown",
                "customer_name": inv.case.customer.full_name if inv.case and inv.case.customer else "Unknown",
                "status": inv.status,
                "risk_assessment": inv.risk_assessment,
                "recommended_action": inv.recommended_action,
                "created_at": str(inv.created_at) if inv.created_at else None,
                "updated_at": str(inv.updated_at) if inv.updated_at else None,
            }
            for inv in investigations
        ]
    }


@router.get("/{investigation_id}")
async def get_investigation(
    investigation_id: uuid.UUID,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Investigation)
        .where(Investigation.id == investigation_id)
        .options(
            selectinload(Investigation.case).selectinload(FraudCase.customer)
        )
    )
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    return {
        "id": str(inv.id),
        "case_id": str(inv.case_id),
        "case_number": inv.case.case_number if inv.case else "Unknown",
        "customer_name": inv.case.customer.full_name if inv.case and inv.case.customer else "Unknown",
        "status": inv.status,
        "findings": inv.findings,
        "evidence_notes": inv.evidence_notes,
        "risk_assessment": inv.risk_assessment,
        "recommended_action": inv.recommended_action,
        "resolution": inv.resolution,
        "created_at": str(inv.created_at) if inv.created_at else None,
        "updated_at": str(inv.updated_at) if inv.updated_at else None,
        "case_details": {
            "case_type": inv.case.case_type if inv.case else None,
            "severity": inv.case.severity if inv.case else None,
            "amount_at_risk": float(inv.case.amount_at_risk) if inv.case else 0,
            "llm_report": inv.case.llm_report if inv.case else None,
            "evidence_summary": inv.case.evidence_summary if inv.case else None,
            "analyst_notes": inv.case.analyst_notes if inv.case else None,
        } if inv.case else None,
    }


@router.patch("/{investigation_id}")
async def update_investigation(
    investigation_id: uuid.UUID,
    req: InvestigationUpdateRequest,
    admin: AdminUser = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Investigation).where(Investigation.id == investigation_id))
    inv = result.scalar_one_or_none()
    if not inv:
        raise HTTPException(status_code=404, detail="Investigation not found")

    if req.status:
        inv.status = req.status
    if req.findings is not None:
        inv.findings = req.findings
    if req.evidence_notes is not None:
        inv.evidence_notes = req.evidence_notes
    if req.risk_assessment:
        inv.risk_assessment = req.risk_assessment
    if req.recommended_action:
        inv.recommended_action = req.recommended_action
    if req.resolution is not None:
        inv.resolution = req.resolution

    inv.updated_at = datetime.now(timezone.utc)

    if req.status == "RESOLVED" and inv.case_id:
        case_result = await db.execute(select(FraudCase).where(FraudCase.id == inv.case_id))
        case = case_result.scalar_one_or_none()
        if case:
            case.status = "RESOLVED"
            case.resolution = req.resolution or inv.resolution
            case.resolved_at = datetime.now(timezone.utc)

    await db.commit()
    return {"success": True, "message": "Investigation updated"}
