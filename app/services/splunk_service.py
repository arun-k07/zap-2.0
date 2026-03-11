"""Splunk HEC integration — stub when SPLUNK_HEC_URL not configured."""
import structlog
from app.core.config import settings

log = structlog.get_logger(__name__)


class SplunkService:
    def __init__(self):
        self.enabled = bool(settings.SPLUNK_HEC_URL)

    async def send_event(self, event: dict) -> None:
        if not self.enabled:
            return
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0, verify=settings.SPLUNK_VERIFY_SSL) as client:
                await client.post(
                    settings.SPLUNK_HEC_URL,
                    headers={"Authorization": f"Splunk {settings.SPLUNK_HEC_TOKEN}"},
                    json={
                        "index": settings.SPLUNK_INDEX,
                        "source": settings.SPLUNK_SOURCE,
                        "sourcetype": settings.SPLUNK_SOURCETYPE,
                        "event": event,
                    },
                )
        except Exception as exc:
            log.warning("splunk_send_failed", error=str(exc))
