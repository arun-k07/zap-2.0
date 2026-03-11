"""app/services/audit_service.py — Immutable audit log writer"""
import hashlib
import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import AuditEvent

log = structlog.get_logger(__name__)


class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log(
        self,
        event_type: str,
        action: str,
        outcome: str,
        actor: str,
        tenant_id: Optional[str] = None,
        actor_ip: Optional[str] = None,
        actor_user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        risk_level: Optional[str] = "low",
        user_id: Optional[str] = None,
    ) -> None:
        """
        Write an immutable audit event record.
        Never raises — audit logging must never break the request flow.
        """
        try:
            content = json.dumps({
                "event_type": event_type,
                "action": action,
                "outcome": outcome,
                "actor": actor,
                "tenant_id": tenant_id,
                "resource_id": resource_id,
                "occurred_at": datetime.now(timezone.utc).isoformat(),
            }, sort_keys=True)
            content_hash = hashlib.sha256(content.encode()).hexdigest()

            event = AuditEvent(
                tenant_id=UUID(tenant_id) if tenant_id else None,
                user_id=UUID(user_id) if user_id else None,
                event_type=event_type,
                action=action,
                outcome=outcome,
                actor=actor,
                actor_ip=actor_ip,
                actor_user_agent=actor_user_agent,
                request_id=request_id,
                resource_type=resource_type,
                resource_id=resource_id,
                details=details,
                risk_level=risk_level,
                content_hash=content_hash,
            )
            self.db.add(event)
            await self.db.flush()

            # Also emit structured log for SIEM forwarding
            log.info(
                "audit_event",
                event_type=event_type,
                action=action,
                outcome=outcome,
                actor=actor,
                risk_level=risk_level,
                resource_id=resource_id,
            )
        except Exception as exc:
            # Never propagate audit logging errors
            log.error("audit_log_failed", error=str(exc), event_type=event_type)
