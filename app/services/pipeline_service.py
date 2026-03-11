"""app/services/pipeline_service.py — CI/CD pipeline management"""
from datetime import datetime, timezone
from typing import Optional, List
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import Pipeline, PipelineStage, PipelineStatus


class PipelineService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_pipeline(self, tenant_id, landing_zone_id, name, triggered_by) -> Pipeline:
        count = (await self.db.execute(select(func.count()).select_from(Pipeline))).scalar() or 0
        pipeline = Pipeline(
            tenant_id=UUID(str(tenant_id)),
            landing_zone_id=UUID(str(landing_zone_id)),
            name=name,
            pipeline_number=count + 1,
            status=PipelineStatus.PENDING,
            triggered_by=UUID(str(triggered_by)),
            trigger_type="api",
        )
        self.db.add(pipeline)
        await self.db.flush()
        return pipeline

    async def update_stage(self, pipeline_id, stage_name, status, output=None, findings=None):
        result = await self.db.execute(
            select(PipelineStage).where(
                PipelineStage.pipeline_id == pipeline_id,
                PipelineStage.stage_name == stage_name
            )
        )
        stage = result.scalar_one_or_none()
        if not stage:
            stage = PipelineStage(
                pipeline_id=pipeline_id,
                stage_name=stage_name,
                stage_order=0,
                status=status,
            )
            self.db.add(stage)
        else:
            stage.status = status
            if output:
                stage.output = output
            if findings:
                stage.findings = findings
            if status == "running":
                stage.started_at = datetime.now(timezone.utc)
            elif status in ("done", "failed"):
                stage.completed_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def update_pipeline_status(self, pipeline_id, status: PipelineStatus):
        result = await self.db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
        pipeline = result.scalar_one_or_none()
        if pipeline:
            pipeline.status = status
            if status in (PipelineStatus.SUCCESS, PipelineStatus.FAILED, PipelineStatus.CANCELLED):
                pipeline.completed_at = datetime.now(timezone.utc)
                if pipeline.started_at:
                    pipeline.duration_seconds = int(
                        (pipeline.completed_at - pipeline.started_at).total_seconds()
                    )
            await self.db.flush()
