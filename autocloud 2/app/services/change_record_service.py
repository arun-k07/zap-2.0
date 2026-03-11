"""app/services/change_record_service.py — Change record management"""
from uuid import UUID
from typing import Optional, Dict, Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import ChangeRecord, ChangeStatus


class ChangeRecordService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upsert_from_servicenow(self, snow_record: Dict[str, Any]):
        sys_id = snow_record.get("sys_id")
        result = await self.db.execute(
            select(ChangeRecord).where(ChangeRecord.servicenow_id == snow_record.get("number"))
        )
        record = result.scalar_one_or_none()
        if record:
            state_map = {
                "scheduled": ChangeStatus.APPROVED,
                "implement": ChangeStatus.IN_PROGRESS,
                "review": ChangeStatus.COMPLETED,
                "closed": ChangeStatus.COMPLETED,
                "cancelled": ChangeStatus.CANCELLED,
            }
            record.status = state_map.get(snow_record.get("state", ""), record.status)
        await self.db.flush()
