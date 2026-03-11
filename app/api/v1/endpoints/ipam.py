"""IPAM API Endpoints"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import CurrentUser, get_current_user, get_db, require_roles
from app.schemas.ipam_schemas import (
    CIDRConflictResponse,
    IPAMBlockCreate,
    IPAMBlockResponse,
    IPAMSubnetCreate,
    IPAMSubnetResponse,
    SubnetPlanResponse,
    UtilizationResponse,
)
from app.services.ipam_service import IPAMService

router = APIRouter(prefix="/ipam", tags=["IPAM"])


@router.get("/blocks", response_model=List[IPAMBlockResponse])
async def list_blocks(
    provider: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = IPAMService(db)
    return await svc.list_blocks(
        tenant_id=str(current_user.tenant_id),
        provider=provider,
        environment=environment,
    )


@router.post("/blocks", response_model=IPAMBlockResponse, status_code=201)
async def create_block(
    payload: IPAMBlockCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(["network_admin", "platform_admin"])),
):
    svc = IPAMService(db)
    return await svc.create_block(str(current_user.tenant_id), payload)


@router.post("/blocks/{block_id}/subnets", response_model=IPAMSubnetResponse, status_code=201)
async def create_subnet(
    block_id: UUID,
    payload: IPAMSubnetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(["network_admin", "platform_admin"])),
):
    svc = IPAMService(db)
    return await svc.create_subnet(str(current_user.tenant_id), str(block_id), payload)


@router.get("/blocks/{block_id}/subnets/suggest", response_model=SubnetPlanResponse)
async def suggest_subnets(
    block_id: UUID,
    prefix_length: int = Query(ge=16, le=30),
    count: int = Query(default=5, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = IPAMService(db)
    from app.models.ipam_models import IPAMBlock
    block = await db.get(IPAMBlock, block_id)
    if not block or str(block.tenant_id) != str(current_user.tenant_id):
        raise HTTPException(status_code=404, detail="Block not found")
    return await svc.suggest_subnets(block.cidr, prefix_length, count)


@router.get("/conflict-check", response_model=CIDRConflictResponse)
async def check_conflict(
    cidr: str = Query(description="CIDR to check, e.g. 10.0.0.0/16"),
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = IPAMService(db)
    return await svc.check_conflict(str(current_user.tenant_id), cidr)


@router.get("/utilization", response_model=UtilizationResponse)
async def get_utilization(
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    svc = IPAMService(db)
    return await svc.get_utilization(str(current_user.tenant_id))
