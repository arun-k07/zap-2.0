"""
Compliance API Endpoints
Security findings, posture assessment, drift, exception workflows
"""

from typing import List, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user, require_permission
from app.db.session import get_db
from app.schemas.schemas import (
    ComplianceFindingResponse,
    ComplianceScoreResponse,
    FindingSuppressRequest,
    PaginatedResponse,
)
from app.services.audit_service import AuditService
from app.services.compliance_service import ComplianceService

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/compliance", tags=["Compliance & Risk"])


@router.get("/score", response_model=ComplianceScoreResponse)
async def get_compliance_score(
    landing_zone_id: Optional[UUID] = Query(None),
    current_user=Depends(require_permission("compliance:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Overall compliance posture score across all frameworks.
    Optionally scoped to a specific landing zone.
    """
    service = ComplianceService(db)
    return await service.get_compliance_score(
        tenant_id=current_user.tenant_id,
        landing_zone_id=landing_zone_id,
    )


@router.get("/findings", response_model=PaginatedResponse)
async def list_findings(
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    framework: Optional[str] = Query(None),
    landing_zone_id: Optional[UUID] = Query(None),
    provider: Optional[str] = Query(None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(require_permission("compliance:read")),
    db: AsyncSession = Depends(get_db),
):
    """List compliance findings with filtering. Results tenant-scoped."""
    service = ComplianceService(db)
    items, total = await service.list_findings(
        tenant_id=current_user.tenant_id,
        severity=severity,
        status=status,
        framework=framework,
        landing_zone_id=landing_zone_id,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=[ComplianceFindingResponse.model_validate(f) for f in items],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + limit) < total,
    )


@router.get("/findings/{finding_id}", response_model=ComplianceFindingResponse)
async def get_finding(
    finding_id: UUID,
    current_user=Depends(require_permission("compliance:read")),
    db: AsyncSession = Depends(get_db),
):
    service = ComplianceService(db)
    finding = await service.get_finding(finding_id, current_user.tenant_id)
    return ComplianceFindingResponse.model_validate(finding)


@router.post("/findings/{finding_id}/suppress", status_code=status.HTTP_200_OK)
async def suppress_finding(
    finding_id: UUID,
    payload: FindingSuppressRequest,
    current_user=Depends(require_permission("compliance:suppress")),
    db: AsyncSession = Depends(get_db),
):
    """
    Suppress a finding with documented reason and optional expiry.
    Requires compliance:suppress permission (Security Lead+).
    All suppressions are audit-logged — cannot be hidden.
    """
    service = ComplianceService(db)
    await service.suppress_finding(
        finding_id=finding_id,
        suppressed_by=current_user.id,
        reason=payload.reason,
        exception_expires_days=payload.exception_expires_days,
        tenant_id=current_user.tenant_id,
    )

    audit_service = AuditService(db)
    await audit_service.log(
        event_type="compliance.suppress",
        action=f"Finding {finding_id} suppressed",
        outcome="success",
        actor=current_user.email,
        tenant_id=str(current_user.tenant_id),
        resource_id=str(finding_id),
        resource_type="compliance_finding",
        risk_level="medium",
        details={"reason": payload.reason, "expires_days": payload.exception_expires_days},
    )

    return {"message": "Finding suppressed", "finding_id": str(finding_id)}


@router.post("/findings/{finding_id}/remediate", status_code=status.HTTP_202_ACCEPTED)
async def auto_remediate_finding(
    finding_id: UUID,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission("compliance:remediate")),
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger automated remediation for a finding where automation exists.
    Not all findings support auto-remediation — manual steps returned for others.
    """
    service = ComplianceService(db)
    finding = await service.get_finding(finding_id, current_user.tenant_id)

    remediation = await service.get_remediation_automation(finding)

    if remediation.is_automated:
        background_tasks.add_task(
            service.execute_remediation,
            finding_id=finding_id,
            executed_by=current_user.id,
        )
        return {
            "automated": True,
            "message": "Automated remediation queued",
            "finding_id": str(finding_id),
        }
    else:
        return {
            "automated": False,
            "manual_steps": remediation.manual_steps,
            "finding_id": str(finding_id),
        }


@router.get("/reports/executive", status_code=status.HTTP_200_OK)
async def executive_compliance_report(
    current_user=Depends(require_permission("reports:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Executive compliance report — overall posture, trends, top risks.
    Suitable for board-level and external audit reporting.
    """
    service = ComplianceService(db)
    return await service.generate_executive_report(tenant_id=current_user.tenant_id)
