"""app/services/golden_image_service.py — Golden image lifecycle"""
from datetime import datetime, timezone
from uuid import UUID
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import GoldenImage, ImageBuildStatus


class GoldenImageService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_id(self, image_id) -> Optional[GoldenImage]:
        result = await self.db.execute(select(GoldenImage).where(GoldenImage.id == UUID(str(image_id))))
        return result.scalar_one_or_none()

    async def update_status(self, image_id, status: ImageBuildStatus):
        image = await self.get_by_id(image_id)
        if image:
            image.status = status
            await self.db.flush()

    async def update_build_stage(self, image_id, stage_name, stage_status, result=None):
        image = await self.get_by_id(image_id)
        if image:
            if stage_status == "running" and not image.build_started_at:
                image.build_started_at = datetime.now(timezone.utc)
            if result and stage_name == "cis_assessment":
                image.cis_score = result.get("cis_score")
            if result and stage_name == "vulnerability_scan":
                image.critical_cve_count = result.get("critical", 0)
                image.high_cve_count = result.get("high", 0)
            await self.db.flush()
