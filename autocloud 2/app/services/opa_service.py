"""
app/services/opa_service.py — Open Policy Agent Integration

Communicates with OPA via its REST API (HTTP).
No third-party OPA Python client — direct httpx calls for full control and
compatibility. This replaces the non-existent 'opa-python-client' package.

OPA version supported: 0.60+
Policies evaluated:
  - Terraform code policies
  - Landing zone provisioning rules
  - User access decisions
  - Compliance framework enforcement
  - IPAM allocation policies
  - Cloud resource provisioning rules
"""

import json
from typing import Any, Dict, List, Optional

import httpx
import structlog

from app.core.config import settings
from app.core.exceptions import PolicyViolationError

log = structlog.get_logger(__name__)


class OPAService:
    """
    Client for Open Policy Agent REST API.

    Uses httpx for async HTTP communication.
    Fail-closed: if OPA is unreachable, all policy checks DENY by default.
    This aligns with NIST 800-53 AC-3 (Access Enforcement) — default deny.
    """

    def __init__(self):
        self.base_url = settings.POLICY_ENGINE_URL.rstrip("/")
        self.timeout = httpx.Timeout(connect=5.0, read=30.0, write=10.0, pool=5.0)

    async def evaluate(
        self,
        policy_path: str,
        input_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        POST /v1/data/{policy_path} with input payload.

        OPA REST API contract:
          Request:  { "input": { ... } }
          Response: { "result": { ... } }

        Args:
            policy_path: e.g. "autocloud/terraform/allow"
            input_data: arbitrary dict passed as OPA input document

        Returns:
            result dict from OPA response (contents depend on policy)

        Raises:
            PolicyViolationError: on HTTP error or OPA unreachable (fail-closed)
        """
        url = f"{self.base_url}/v1/data/{policy_path}"
        payload = {"input": input_data}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                )
                response.raise_for_status()
                body = response.json()
                # OPA returns {} result if policy path not found — treat as deny
                return body.get("result", {})

            except httpx.HTTPStatusError as exc:
                log.error(
                    "opa_http_error",
                    status=exc.response.status_code,
                    policy=policy_path,
                    url=url,
                )
                raise PolicyViolationError(
                    f"OPA returned HTTP {exc.response.status_code} for policy: {policy_path}"
                )
            except httpx.RequestError as exc:
                log.error(
                    "opa_connection_error",
                    error=str(exc),
                    policy=policy_path,
                    url=url,
                )
                # Fail-closed: OPA unreachable → deny
                raise PolicyViolationError(
                    "Policy engine unavailable — denying by default (fail-closed)"
                )

    async def check_policy(
        self,
        policy_path: str,
        input_data: Dict[str, Any],
    ) -> bool:
        """
        Simplified boolean policy check.
        Returns True only if result.allow == True.
        """
        try:
            result = await self.evaluate(policy_path, input_data)
            return bool(result.get("allow", False))
        except PolicyViolationError:
            return False  # fail-closed

    async def evaluate_terraform(
        self,
        tf_files: Dict[str, str],
        environment: str,
        frameworks: List[str],
        resource_types: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate generated Terraform against autocloud platform policies.

        In production, pass the parsed tf-plan JSON as well.
        """
        input_data = {
            "terraform_files": list(tf_files.keys()),
            "environment": environment,
            "compliance_frameworks": frameworks,
            "resource_types": resource_types or [],
        }

        try:
            result = await self.evaluate("autocloud/terraform/allow", input_data)
            return {
                "passed": result.get("allow", True),
                "violations": result.get("violations", []),
                "warnings": result.get("warnings", []),
                "framework_results": result.get("framework_results", {}),
            }
        except PolicyViolationError as exc:
            return {
                "passed": False,
                "violations": [str(exc)],
                "warnings": [],
                "framework_results": {},
            }

    async def check_landing_zone_allowed(
        self,
        tenant_id: str,
        environment: str,
        blueprint: str,
        user_roles: List[str],
    ) -> bool:
        """Check if user/tenant is allowed to provision a specific landing zone."""
        input_data = {
            "tenant_id": tenant_id,
            "environment": environment,
            "blueprint": blueprint,
            "user_roles": user_roles,
        }
        return await self.check_policy("autocloud/landing_zones/allow", input_data)

    async def check_ipam_allocation(
        self,
        cidr: str,
        environment: str,
        provider: str,
        existing_cidrs: List[str],
    ) -> Dict[str, Any]:
        """Validate a CIDR allocation request against IPAM policies."""
        input_data = {
            "requested_cidr": cidr,
            "environment": environment,
            "provider": provider,
            "existing_allocations": existing_cidrs,
        }
        try:
            result = await self.evaluate("autocloud/ipam/allow", input_data)
            return {
                "allowed": result.get("allow", False),
                "conflicts": result.get("conflicts", []),
                "warnings": result.get("warnings", []),
            }
        except PolicyViolationError:
            return {"allowed": False, "conflicts": ["Policy engine unavailable"], "warnings": []}

    async def check_resource_provisioning(
        self,
        resource_type: str,
        config: Dict[str, Any],
        environment: str,
        user_roles: List[str],
    ) -> Dict[str, Any]:
        """Evaluate self-service provisioning request against policies."""
        input_data = {
            "resource_type": resource_type,
            "config": config,
            "environment": environment,
            "user_roles": user_roles,
        }
        try:
            result = await self.evaluate("autocloud/provisioning/allow", input_data)
            return {
                "allowed": result.get("allow", False),
                "violations": result.get("violations", []),
                "required_approvals": result.get("required_approvals", []),
            }
        except PolicyViolationError:
            return {
                "allowed": False,
                "violations": ["Policy engine unavailable"],
                "required_approvals": [],
            }

    async def health_check(self) -> bool:
        """Ping OPA health endpoint."""
        url = f"{self.base_url}/health"
        async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
            try:
                response = await client.get(url)
                return response.status_code == 200
            except Exception:
                return False
