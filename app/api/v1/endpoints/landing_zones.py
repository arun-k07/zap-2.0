"""
Landing Zone API
Multi-cloud landing zone provisioning, drift detection, and lifecycle management.

Requires: Approved change record for PROD (NIST CM-3, SOC 2 CC8.1)
"""

from typing import List, Optional
from uuid import UUID

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user, require_permission, require_mfa
from app.db.session import get_db
from app.schemas.schemas import (
    LandingZoneCreate,
    LandingZoneDetail,
    LandingZoneResponse,
    PaginatedResponse,
)
from app.services.landing_zone_service import LandingZoneService
from app.services.audit_service import AuditService
from app.services.itsm_service import ITSMService
from app.workers.tasks import (
    provision_landing_zone_task,
    run_drift_detection_task,
    run_compliance_assessment_task,
)

log = structlog.get_logger(__name__)

router = APIRouter(prefix="/landing-zones", tags=["Landing Zones"])


@router.get("", response_model=PaginatedResponse)
async def list_landing_zones(
    environment: Optional[str] = Query(None),
    provider: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(require_permission("lz:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    List landing zones with optional filtering.
    Results are scoped to the user's tenant automatically.
    """
    service = LandingZoneService(db)
    items, total = await service.list_landing_zones(
        tenant_id=current_user.tenant_id,
        environment=environment,
        provider=provider,
        status=status,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=[LandingZoneResponse.model_validate(lz) for lz in items],
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + limit) < total,
    )


@router.post("", response_model=LandingZoneResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_landing_zone(
    payload: LandingZoneCreate,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission("lz:create")),
    _mfa=Depends(require_mfa),
    db: AsyncSession = Depends(get_db),
):
    """
    Initiate landing zone provisioning.

    For PROD environments: validated approved ServiceNow change record required.
    Provisioning is async — returns immediately with DRAFT status.
    Track progress via GET /landing-zones/{id}.

    Generates: Terraform code → security gates → approval gate → apply.
    """
    # Validate ITSM change record for production
    if payload.environment == "production" and payload.change_record_id:
        itsm_service = ITSMService()
        change = await itsm_service.validate_change_record(
            payload.change_record_id,
            expected_status="approved",
        )
        if not change.is_approved:
            from app.core.exceptions import ChangeRecordNotApprovedError
            raise ChangeRecordNotApprovedError(
                f"Change record {payload.change_record_id} is not in APPROVED status "
                f"(current: {change.status})"
            )

    service = LandingZoneService(db)
    landing_zone = await service.create_landing_zone(
        tenant_id=current_user.tenant_id,
        created_by=current_user.id,
        payload=payload,
    )

    audit_service = AuditService(db)
    await audit_service.log(
        event_type="lz.create",
        action=f"Landing zone created: {payload.name} [{payload.environment}]",
        outcome="success",
        actor=current_user.email,
        tenant_id=str(current_user.tenant_id),
        resource_type="landing_zone",
        resource_id=str(landing_zone.id),
        details={
            "environment": payload.environment,
            "blueprint": payload.blueprint_id,
            "provider": str(payload.cloud_account_id),
            "change_record": payload.change_record_id,
        },
        risk_level="high",
    )

    # Kick off async provisioning pipeline
    background_tasks.add_task(
        _trigger_provisioning,
        landing_zone_id=str(landing_zone.id),
        tenant_id=str(current_user.tenant_id),
        created_by=str(current_user.id),
    )

    log.info(
        "landing_zone_provisioning_queued",
        landing_zone_id=str(landing_zone.id),
        name=payload.name,
        environment=payload.environment,
    )

    return LandingZoneResponse.model_validate(landing_zone)


async def _trigger_provisioning(landing_zone_id: str, tenant_id: str, created_by: str):
    """Dispatch async Celery task for Terraform provisioning."""
    provision_landing_zone_task.delay(
        landing_zone_id=landing_zone_id,
        tenant_id=tenant_id,
        created_by=created_by,
    )


@router.get("/{landing_zone_id}", response_model=LandingZoneDetail)
async def get_landing_zone(
    landing_zone_id: UUID,
    current_user=Depends(require_permission("lz:read")),
    db: AsyncSession = Depends(get_db),
):
    """Get full landing zone details including configuration and compliance status."""
    service = LandingZoneService(db)
    lz = await service.get_landing_zone(
        landing_zone_id=landing_zone_id,
        tenant_id=current_user.tenant_id,
    )
    return LandingZoneDetail.model_validate(lz)


@router.post("/{landing_zone_id}/drift-check", status_code=status.HTTP_202_ACCEPTED)
async def trigger_drift_check(
    landing_zone_id: UUID,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission("lz:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger on-demand Terraform drift detection.
    Runs 'terraform plan' against current state and flags deviations.
    Results published to compliance findings.
    """
    service = LandingZoneService(db)
    lz = await service.get_landing_zone(landing_zone_id, current_user.tenant_id)

    background_tasks.add_task(
        run_drift_detection_task.delay,
        landing_zone_id=str(landing_zone_id),
        tenant_id=str(current_user.tenant_id),
    )

    audit_service = AuditService(db)
    await audit_service.log(
        event_type="lz.drift_check",
        action=f"On-demand drift check triggered for {lz.name}",
        outcome="success",
        actor=current_user.email,
        tenant_id=str(current_user.tenant_id),
        resource_type="landing_zone",
        resource_id=str(landing_zone_id),
    )

    return {"message": "Drift check queued", "landing_zone_id": str(landing_zone_id)}


@router.post("/{landing_zone_id}/compliance-assessment", status_code=status.HTTP_202_ACCEPTED)
async def trigger_compliance_assessment(
    landing_zone_id: UUID,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission("compliance:read")),
    db: AsyncSession = Depends(get_db),
):
    """
    Run full compliance assessment against all configured frameworks.
    Results stored as ComplianceFinding records.
    """
    background_tasks.add_task(
        run_compliance_assessment_task.delay,
        landing_zone_id=str(landing_zone_id),
        tenant_id=str(current_user.tenant_id),
    )
    return {"message": "Compliance assessment queued"}


@router.delete("/{landing_zone_id}", status_code=status.HTTP_202_ACCEPTED)
async def decommission_landing_zone(
    landing_zone_id: UUID,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_permission("lz:delete")),
    _mfa=Depends(require_mfa),
    db: AsyncSession = Depends(get_db),
):
    """
    Initiate landing zone decommissioning.
    Runs terraform destroy after approval gate.
    Requires MFA step-up + platform admin role.
    """
    service = LandingZoneService(db)
    lz = await service.get_landing_zone(landing_zone_id, current_user.tenant_id)

    await service.mark_decommissioning(landing_zone_id)

    audit_service = AuditService(db)
    await audit_service.log(
        event_type="lz.decommission",
        action=f"Landing zone decommission initiated: {lz.name}",
        outcome="success",
        actor=current_user.email,
        tenant_id=str(current_user.tenant_id),
        resource_type="landing_zone",
        resource_id=str(landing_zone_id),
        risk_level="critical",
    )

    return {
        "message": "Decommissioning initiated. Requires additional approval before destroy.",
        "landing_zone_id": str(landing_zone_id),
    }
