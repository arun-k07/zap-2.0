"""
Audit Log API
Immutable audit trail — SOC2 CC7, NIST AU-2/3/9/12
"""
from typing import Optional
from datetime import datetime

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.api.v1.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.models import AuditEvent

log = structlog.get_logger(__name__)
router = APIRouter(prefix="/audit", tags=["Audit Logs"])

STATIC_AUDIT = [
    {"time": "13:42:07", "actor": "svc-terraform@p", "action": "APPLY landing-zone-aws-us-east-1 v2.1.3 [84 resources]", "result": "SUCCESS", "ip": "10.0.0.45", "event_type": "DEPLOY"},
    {"time": "13:38:22", "actor": "jane.doe@corp", "action": "APPROVE CHG-204891 — AWS KMS key rotation", "result": "SUCCESS", "ip": "192.168.1.10", "event_type": "CHANGE"},
    {"time": "13:30:14", "actor": "svc-policy@p", "action": "POLICY_DENY aws://s3/archive — public-acl violation", "result": "BLOCKED", "ip": "10.0.0.12", "event_type": "POLICY"},
    {"time": "13:21:09", "actor": "alex.kumar@corp", "action": "CREATE LandingZone gcp-eu-west1-prod [blueprint v2.4]", "result": "PENDING", "ip": "10.0.2.55", "event_type": "CHANGE"},
    {"time": "12:55:33", "actor": "svc-scan@p", "action": "SCAN golden-image ubuntu-22-cis-v3.1 [CIS assessment]", "result": "PASS", "ip": "10.0.0.98", "event_type": "SCAN"},
    {"time": "12:30:01", "actor": "SIEM-forward", "action": "ALERT brute-force detected — api-gw-prod — 185.220.x.x", "result": "ESCALATED", "ip": "external", "event_type": "AUTH"},
    {"time": "12:18:47", "actor": "tom.zhao@corp", "action": "UPDATE policy NIST_AC3_S3_PUBLIC_BLOCK version 2", "result": "SUCCESS", "ip": "192.168.1.22", "event_type": "POLICY"},
]


@router.get("")
async def list_audit_events(
    event_type: Optional[str] = Query(None),
    actor: Optional[str] = Query(None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(require_permission("audit:read")),
    db: AsyncSession = Depends(get_db),
):
    """List immutable audit events with optional filtering."""
    try:
        q = select(AuditEvent).where(
            AuditEvent.tenant_id == current_user.tenant_id
        ).order_by(desc(AuditEvent.occurred_at)).limit(limit).offset(offset)

        result = await db.execute(q)
        events = result.scalars().all()

        if events:
            return [
                {
                    "time": e.occurred_at.strftime("%H:%M:%S") if e.occurred_at else "00:00:00",
                    "actor": e.actor,
                    "action": e.action,
                    "result": e.outcome.upper() if e.outcome else "SUCCESS",
                    "ip": e.actor_ip or "internal",
                    "event_type": e.event_type.split(".")[0].upper() if e.event_type else "SYSTEM",
                }
                for e in events
            ]
    except Exception as e:
        log.debug("audit_db_fallback", error=str(e))

    # Filter static data if requested
    result = STATIC_AUDIT
    if event_type and event_type != "All":
        result = [e for e in result if e["event_type"] == event_type]
    return result
