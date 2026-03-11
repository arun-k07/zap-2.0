"""app/services/landing_zone_service.py — Landing Zone business logic"""
from datetime import datetime, timezone
from typing import Optional, Tuple, List
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import LandingZone, LandingZoneStatus, EnvironmentType
from app.schemas.schemas import LandingZoneCreate
from app.core.exceptions import ResourceNotFoundError


class LandingZoneService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_landing_zones(self, tenant_id, environment=None, provider=None, status=None, limit=50, offset=0) -> Tuple[List, int]:
        q = select(LandingZone).where(LandingZone.tenant_id == tenant_id, LandingZone.deleted_at.is_(None))
        if environment:
            q = q.where(LandingZone.environment == environment)
        if status:
            q = q.where(LandingZone.status == status)
        total_q = select(func.count()).select_from(q.subquery())
        total = (await self.db.execute(total_q)).scalar()
        q = q.limit(limit).offset(offset)
        result = await self.db.execute(q)
        return result.scalars().all(), total

    async def create_landing_zone(self, tenant_id, created_by, payload: LandingZoneCreate) -> LandingZone:
        lz = LandingZone(
            tenant_id=tenant_id,
            cloud_account_id=payload.cloud_account_id,
            name=payload.name,
            environment=payload.environment,
            blueprint_id=payload.blueprint_id,
            blueprint_version="2.1.3",
            region=payload.region,
            compliance_frameworks=payload.security_config.compliance_frameworks,
            configuration={
                "identity": payload.identity_config.model_dump(),
                "network": payload.network_config.model_dump(),
                "security": payload.security_config.model_dump(),
            },
            tags=payload.tags,
            cidr_block=payload.network_config.cidr_block,
            status=LandingZoneStatus.DRAFT,
        )
        self.db.add(lz)
        await self.db.flush()
        return lz

    async def get_landing_zone(self, landing_zone_id, tenant_id) -> LandingZone:
        result = await self.db.execute(
            select(LandingZone).where(LandingZone.id == landing_zone_id, LandingZone.tenant_id == tenant_id)
        )
        lz = result.scalar_one_or_none()
        if not lz:
            raise ResourceNotFoundError("Landing zone")
        return lz

    async def get_by_id(self, landing_zone_id) -> Optional[LandingZone]:
        result = await self.db.execute(select(LandingZone).where(LandingZone.id == UUID(str(landing_zone_id))))
        return result.scalar_one_or_none()

    async def update_status(self, landing_zone_id, status: LandingZoneStatus):
        lz = await self.get_by_id(landing_zone_id)
        if lz:
            lz.status = status
            await self.db.flush()

    async def update_last_applied(self, landing_zone_id):
        lz = await self.get_by_id(landing_zone_id)
        if lz:
            lz.last_applied_at = datetime.now(timezone.utc)
            await self.db.flush()

    async def update_drift_status(self, landing_zone_id, drift_detected, drifted_resources):
        lz = await self.get_by_id(landing_zone_id)
        if lz:
            lz.drift_detected = drift_detected
            lz.last_drift_check_at = datetime.now(timezone.utc)
            if drift_detected:
                lz.status = LandingZoneStatus.DRIFTED
            await self.db.flush()

    async def update_compliance_score(self, landing_zone_id, score: int):
        lz = await self.get_by_id(landing_zone_id)
        if lz:
            lz.compliance_score = score
            await self.db.flush()

    async def mark_decommissioning(self, landing_zone_id):
        await self.update_status(landing_zone_id, LandingZoneStatus.DECOMMISSIONING)
