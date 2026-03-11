"""
app/services/itsm_service.py — ServiceNow Integration

Bidirectional sync with ServiceNow for change management.
Aligns with: SOC 2 CC8.1, NIST CM-3, ISO 27001 A.12.1.2
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional
import httpx
import structlog
from app.core.config import settings

log = structlog.get_logger(__name__)


@dataclass
class ChangeRecord:
    sys_id: str
    number: str
    state: str
    short_description: str
    risk: str
    is_approved: bool
    approval_status: str
    status: str


class ITSMService:
    """ServiceNow REST API client."""

    def __init__(self):
        self.base_url = settings.SERVICENOW_URL
        self.table = settings.SERVICENOW_CHANGE_TABLE
        self.timeout = httpx.Timeout(30.0)

    def _auth(self):
        """Basic auth — in production use OAuth 2.0 client credentials."""
        return (settings.SERVICENOW_USER, "from-vault")

    async def validate_change_record(
        self,
        change_number: str,
        expected_status: str = "approved",
    ) -> ChangeRecord:
        """
        Validate a change record exists and is in the expected approval state.
        Called before any PROD provisioning operation.
        """
        if not self.base_url:
            log.warning("servicenow_not_configured", change=change_number)
            # Allow through if ITSM not configured (dev mode)
            return ChangeRecord(
                sys_id="dev-bypass",
                number=change_number,
                state="approved",
                short_description="ITSM not configured — dev bypass",
                risk="low",
                is_approved=True,
                approval_status="approved",
                status="approved",
            )

        url = f"{self.base_url}/api/now/table/{self.table}"
        params = {
            "sysparm_query": f"number={change_number}",
            "sysparm_fields": "sys_id,number,state,short_description,risk,approval",
            "sysparm_limit": 1,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, params=params, auth=self._auth())
            response.raise_for_status()
            results = response.json().get("result", [])

            if not results:
                raise ValueError(f"Change record {change_number} not found in ServiceNow")

            record = results[0]
            approval_status = record.get("approval", "not_requested")
            state = record.get("state", "")
            is_approved = approval_status == "approved" and state in ("scheduled", "implement")

            return ChangeRecord(
                sys_id=record["sys_id"],
                number=record["number"],
                state=state,
                short_description=record.get("short_description", ""),
                risk=record.get("risk", "medium"),
                is_approved=is_approved,
                approval_status=approval_status,
                status=state,
            )

    async def create_change_request(
        self,
        title: str,
        description: str,
        risk: str = "medium",
        change_type: str = "standard",
        assignment_group: str = "Platform Engineering",
    ) -> str:
        """Create a new change request in ServiceNow. Returns the CHG number."""
        if not self.base_url:
            log.warning("servicenow_not_configured")
            return f"CHG-DEV-{__import__('time').time_ns()}"

        url = f"{self.base_url}/api/now/table/{self.table}"
        payload = {
            "short_description": title,
            "description": description,
            "risk": risk,
            "type": change_type,
            "assignment_group": assignment_group,
            "category": "Cloud Platform",
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload, auth=self._auth())
            response.raise_for_status()
            result = response.json().get("result", {})
            number = result.get("number", "")
            log.info("servicenow_change_created", number=number)
            return number

    async def fetch_recent_changes(
        self,
        tenant_id: str,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Fetch recently updated change records for sync."""
        if not self.base_url:
            return []

        url = f"{self.base_url}/api/now/table/{self.table}"
        params = {
            "sysparm_query": (
                "u_tenant_id=" + tenant_id +
                "^sys_updated_onONLast 5 minutes@javascript:gs.beginningOfLast5Minutes()"
                "@javascript:gs.endOfLast5Minutes()"
            ),
            "sysparm_limit": limit,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.get(url, params=params, auth=self._auth())
                response.raise_for_status()
                return response.json().get("result", [])
            except Exception as exc:
                log.error("servicenow_fetch_error", error=str(exc))
                return []

    async def update_change_status(
        self,
        sys_id: str,
        state: str,
        work_notes: Optional[str] = None,
    ) -> None:
        """Update a ServiceNow change record state (push sync)."""
        if not self.base_url:
            return

        url = f"{self.base_url}/api/now/table/{self.table}/{sys_id}"
        payload: Dict[str, str] = {"state": state}
        if work_notes:
            payload["work_notes"] = work_notes

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.patch(url, json=payload, auth=self._auth())
                response.raise_for_status()
            except Exception as exc:
                log.error("servicenow_update_error", sys_id=sys_id, error=str(exc))
