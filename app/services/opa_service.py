"""OPA Policy Engine Service — uses httpx REST calls to OPA server."""
import httpx
import structlog
from app.core.config import settings

log = structlog.get_logger(__name__)


class OPAService:
    def __init__(self):
        self.base_url = settings.POLICY_ENGINE_URL

    async def evaluate(self, policy_path: str, input_data: dict) -> dict:
        """Evaluate a policy against input data."""
        url = f"{self.base_url}/v1/data/{policy_path}"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(url, json={"input": input_data})
                response.raise_for_status()
                result = response.json()
                return result.get("result", {})
        except httpx.HTTPError as exc:
            log.error("opa_request_failed", error=str(exc), policy=policy_path)
            # Fail open for development; fail closed in production
            return {"allow": settings.ENVIRONMENT == "development", "violations": []}

    async def health(self) -> bool:
        """Check OPA server health."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                r = await client.get(f"{self.base_url}/health")
                return r.status_code == 200
        except Exception:
            return False
