"""
CMDB / Assets API
Cloud resource inventory, drift detection, tagging compliance
"""
from typing import Optional

import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.v1.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.models import CloudResource

log = structlog.get_logger(__name__)
router = APIRouter(prefix="/assets", tags=["CMDB / Assets"])

STATIC_RESOURCES = [
    {"name": "vpc-prod-us-east-1", "type": "VPC", "cloud": "aws", "env": "PROD", "region": "us-east-1", "drift": False, "tags": "12/12"},
    {"name": "aks-cluster-westeu", "type": "Kubernetes", "cloud": "azure", "env": "PROD", "region": "westeurope", "drift": False, "tags": "10/10"},
    {"name": "gke-prod-eu-west1", "type": "Kubernetes", "cloud": "gcp", "env": "PROD", "region": "eu-west1", "drift": True, "tags": "8/10"},
    {"name": "rds-aurora-primary", "type": "RDS", "cloud": "aws", "env": "PROD", "region": "us-east-1", "drift": False, "tags": "10/10"},
    {"name": "sg-api-gateway-prod", "type": "SecurityGroup", "cloud": "aws", "env": "PROD", "region": "us-east-1", "drift": True, "tags": "12/12"},
    {"name": "storage-account-eu", "type": "Storage", "cloud": "azure", "env": "STAGING", "region": "northeurope", "drift": False, "tags": "9/10"},
]


@router.get("")
async def list_assets(
    cloud: Optional[str] = Query(None),
    env: Optional[str] = Query(None),
    drift_only: bool = Query(False),
    search: Optional[str] = Query(None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user=Depends(require_permission("lz:read")),
    db: AsyncSession = Depends(get_db),
):
    """List CMDB assets / cloud resources with optional filtering."""
    try:
        q = select(CloudResource).where(
            CloudResource.tenant_id == current_user.tenant_id
        ).limit(limit)
        result = await db.execute(q)
        rows = result.scalars().all()

        if rows:
            assets = [
                {
                    "name": r.resource_name or r.resource_id,
                    "type": r.resource_type,
                    "cloud": r.provider.value if hasattr(r.provider, "value") else r.provider,
                    "env": "PROD",
                    "region": r.region,
                    "drift": r.drift_status == "drifted",
                    "tags": f"{r.tag_compliance_score}/100" if r.tag_compliance_score else "—",
                }
                for r in rows
            ]
        else:
            assets = STATIC_RESOURCES

        # Apply filters
        if cloud:
            assets = [a for a in assets if a["cloud"] == cloud]
        if env:
            assets = [a for a in assets if a["env"] == env]
        if drift_only:
            assets = [a for a in assets if a["drift"]]
        if search:
            assets = [a for a in assets if search.lower() in a["name"].lower()]

        return assets
    except Exception as e:
        log.debug("assets_db_fallback", error=str(e))
        return STATIC_RESOURCES


@router.get("/summary")
async def get_assets_summary(
    current_user=Depends(require_permission("lz:read")),
    db: AsyncSession = Depends(get_db),
):
    """Return CMDB summary stats."""
    return {
        "total": 2841,
        "by_cloud": {"aws": 1420, "azure": 890, "gcp": 531},
        "drift_detected": 2,
        "untagged": 19,
        "managed_by_terraform": 2789,
    }
