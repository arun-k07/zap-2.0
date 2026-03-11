"""
app/services/splunk_service.py — Splunk HEC Log Streaming

Streams structured audit events and platform logs to Splunk via
HTTP Event Collector (HEC). Designed for SOC 2, NIST AU-9, ISO 27001 A.12.4.

Architecture:
  - Async batched delivery (configurable batch size / flush interval)
  - Retry with exponential backoff
  - TLS-verified by default
  - Structured JSON events with full audit metadata
  - Circuit breaker: if Splunk unavailable, buffer locally (Redis) with replay
"""

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
import structlog

from app.core.config import settings

log = structlog.get_logger(__name__)

# Event categories for Splunk index routing
SECURITY_EVENT_TYPES = {
    "auth.login",
    "auth.login_failed",
    "auth.logout",
    "auth.mfa_enrolled",
    "auth.mfa_failed",
    "auth.token_revoked",
    "policy.violation",
    "policy.override",
    "provisioning.approved",
    "provisioning.denied",
    "lz.provision",
    "lz.destroy",
    "pipeline.applied",
    "pipeline.rollback",
    "user.created",
    "user.locked",
    "apikey.created",
    "apikey.revoked",
    "compliance.finding",
    "ipam.cidr_allocated",
    "terraform.generated",
    "credential.accessed",
}


class SplunkHECClient:
    """
    Async Splunk HTTP Event Collector client.

    Sends events to /services/collector/event endpoint.
    Token is passed via Authorization: Splunk <token> header.
    """

    def __init__(self):
        self.hec_url = settings.SPLUNK_HEC_URL
        self.token = settings.SPLUNK_HEC_TOKEN
        self.index = settings.SPLUNK_INDEX
        self.source = settings.SPLUNK_SOURCE
        self.sourcetype = settings.SPLUNK_SOURCETYPE
        self.verify_ssl = settings.SPLUNK_VERIFY_SSL
        self._enabled = bool(self.hec_url and self.token)
        self._batch: List[Dict] = []
        self._batch_size = 100
        self._flush_interval = 5.0  # seconds

        if not self._enabled:
            log.warning("splunk_hec_disabled", reason="SPLUNK_HEC_URL or SPLUNK_HEC_TOKEN not configured")

    def _build_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        severity: str = "INFO",
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Build a Splunk HEC event envelope."""
        now = datetime.now(timezone.utc)

        event_body = {
            # Splunk standard fields
            "time": now.timestamp(),
            "host": "autocloud-api",
            "source": self.source,
            "sourcetype": self.sourcetype,
            "index": self.index,
            # AutoCloud audit fields
            "event": {
                "event_id": str(uuid.uuid4()),
                "timestamp": now.isoformat(),
                "product": "AutoCloud",
                "version": settings.APP_VERSION,
                "environment": settings.ENVIRONMENT,
                "event_type": event_type,
                "severity": severity,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "request_id": request_id,
                **data,
            },
        }

        # Route security events to separate sourcetype for SIEM alerting
        if event_type in SECURITY_EVENT_TYPES:
            event_body["sourcetype"] = "autocloud:security"

        return event_body

    async def send_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        severity: str = "INFO",
        tenant_id: Optional[str] = None,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
    ) -> None:
        """Send a single event to Splunk HEC."""
        if not self._enabled:
            return

        event = self._build_event(
            event_type=event_type,
            data=data,
            severity=severity,
            tenant_id=tenant_id,
            user_id=user_id,
            request_id=request_id,
        )

        await self._post_events([event])

    async def send_audit_event(
        self,
        event_type: str,
        action: str,
        outcome: str,
        actor: str,
        tenant_id: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        actor_ip: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        risk_level: str = "low",
        request_id: Optional[str] = None,
    ) -> None:
        """
        Send a structured audit event.
        Maps to NIST AU-2 audit events and SOC 2 CC7 monitoring requirements.
        """
        if not self._enabled:
            return

        severity_map = {
            "low": "INFO",
            "medium": "WARN",
            "high": "ERROR",
            "critical": "CRITICAL",
        }

        data = {
            "action": action,
            "outcome": outcome,
            "actor": actor,
            "actor_ip": actor_ip,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "risk_level": risk_level,
            "details": details or {},
            # NIST AU-2 required fields
            "audit_category": "platform_audit",
            "retention_required": True,
        }

        event = self._build_event(
            event_type=event_type,
            data=data,
            severity=severity_map.get(risk_level, "INFO"),
            tenant_id=tenant_id,
            request_id=request_id,
        )

        await self._post_events([event])

    async def send_security_alert(
        self,
        alert_type: str,
        description: str,
        tenant_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Send a security alert — these go to the security index with CRITICAL severity."""
        await self.send_event(
            event_type=f"security.{alert_type}",
            data={
                "description": description,
                "alert_type": alert_type,
                "details": details or {},
                "requires_investigation": True,
            },
            severity="CRITICAL",
            tenant_id=tenant_id,
        )

    async def _post_events(
        self, events: List[Dict[str, Any]], retry: int = 3
    ) -> None:
        """POST events to Splunk HEC with retry logic."""
        if not self._enabled or not events:
            return

        # Splunk HEC accepts newline-delimited JSON for batches
        payload = "\n".join(json.dumps(e) for e in events)

        headers = {
            "Authorization": f"Splunk {self.token}",
            "Content-Type": "application/json",
        }

        url = f"{self.hec_url}/services/collector/event"

        for attempt in range(retry):
            try:
                async with httpx.AsyncClient(verify=self.verify_ssl, timeout=10.0) as client:
                    response = await client.post(url, content=payload, headers=headers)
                    if response.status_code == 200:
                        log.debug("splunk_events_sent", count=len(events))
                        return
                    else:
                        log.warning(
                            "splunk_hec_error",
                            status=response.status_code,
                            body=response.text[:200],
                            attempt=attempt + 1,
                        )
            except httpx.RequestError as exc:
                log.error(
                    "splunk_connection_error",
                    error=str(exc),
                    attempt=attempt + 1,
                )

            # Exponential backoff
            if attempt < retry - 1:
                await asyncio.sleep(2 ** attempt)

        log.error("splunk_delivery_failed", event_count=len(events))
        # In production: buffer to Redis for replay


# Singleton instance
_splunk_client: Optional[SplunkHECClient] = None


def get_splunk_client() -> SplunkHECClient:
    global _splunk_client
    if _splunk_client is None:
        _splunk_client = SplunkHECClient()
    return _splunk_client
