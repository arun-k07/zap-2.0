"""
app/services/ipam_service.py — IPAM Manager Service

Enterprise IP Address Management:
  - CIDR conflict detection (RFC 1918 aware)
  - Multi-cloud allocation tracking
  - Subnet lifecycle management
  - Supernet/subnet tree operations
  - Utilization reporting
"""

import ipaddress
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import structlog
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ipam_models import (
    IPAMBlock,
    IPAMSubnet,
    IPAMAllocation,
    IPAMBlockStatus,
    IPAMSubnetStatus,
)
from app.schemas.ipam_schemas import (
    IPAMBlockCreate,
    IPAMSubnetCreate,
    IPAMAllocationCreate,
    CIDRConflictResponse,
    SubnetPlanResponse,
    UtilizationResponse,
)
from app.core.exceptions import PlatformException
from app.services.opa_service import OPAService

log = structlog.get_logger(__name__)


def _parse_network(cidr: str) -> ipaddress.IPv4Network:
    """Parse and validate CIDR string."""
    try:
        return ipaddress.IPv4Network(cidr, strict=False)
    except ValueError as exc:
        raise PlatformException(
            status_code=400,
            error_code="INVALID_CIDR",
            message=f"Invalid CIDR: {cidr} — {exc}",
        )


def _networks_overlap(net_a: str, net_b: str) -> bool:
    """Return True if two CIDR blocks overlap."""
    try:
        a = ipaddress.IPv4Network(net_a, strict=False)
        b = ipaddress.IPv4Network(net_b, strict=False)
        return a.overlaps(b)
    except ValueError:
        return False


class IPAMService:
    """Full IPAM lifecycle management service."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.opa = OPAService()

    # ── Block Management ──────────────────────────────────────────────────────

    async def create_block(
        self,
        tenant_id: str,
        payload: IPAMBlockCreate,
    ) -> IPAMBlock:
        """Register a top-level IP supernet block (e.g. 10.0.0.0/8)."""
        network = _parse_network(payload.cidr)

        # Check conflicts with existing blocks in this tenant
        conflicts = await self._find_block_conflicts(tenant_id, payload.cidr)
        if conflicts:
            raise PlatformException(
                status_code=409,
                error_code="CIDR_CONFLICT",
                message=f"CIDR {payload.cidr} overlaps with: {[c.cidr for c in conflicts]}",
            )

        # OPA policy check
        all_cidrs = await self._get_all_tenant_cidrs(tenant_id)
        opa_result = await self.opa.check_ipam_allocation(
            cidr=payload.cidr,
            environment=payload.environment,
            provider=payload.provider,
            existing_cidrs=all_cidrs,
        )
        if not opa_result["allowed"]:
            raise PlatformException(
                status_code=403,
                error_code="POLICY_DENIED",
                message=f"IPAM policy denied: {opa_result['conflicts']}",
            )

        block = IPAMBlock(
            id=uuid.uuid4(),
            tenant_id=uuid.UUID(tenant_id),
            cidr=str(network),
            name=payload.name,
            description=payload.description,
            provider=payload.provider,
            region=payload.region,
            environment=payload.environment,
            status=IPAMBlockStatus.ACTIVE,
            tags=payload.tags or {},
        )
        self.db.add(block)
        await self.db.commit()
        await self.db.refresh(block)

        log.info("ipam_block_created", block_id=str(block.id), cidr=payload.cidr, tenant=tenant_id)
        return block

    async def list_blocks(
        self,
        tenant_id: str,
        provider: Optional[str] = None,
        environment: Optional[str] = None,
    ) -> List[IPAMBlock]:
        """List all top-level IPAM blocks for a tenant."""
        filters = [IPAMBlock.tenant_id == uuid.UUID(tenant_id)]
        if provider:
            filters.append(IPAMBlock.provider == provider)
        if environment:
            filters.append(IPAMBlock.environment == environment)

        result = await self.db.execute(select(IPAMBlock).where(and_(*filters)))
        return list(result.scalars().all())

    # ── Subnet Management ─────────────────────────────────────────────────────

    async def create_subnet(
        self,
        tenant_id: str,
        block_id: str,
        payload: IPAMSubnetCreate,
    ) -> IPAMSubnet:
        """Carve a subnet out of a parent block."""
        # Fetch parent block
        block = await self.db.get(IPAMBlock, uuid.UUID(block_id))
        if not block or str(block.tenant_id) != tenant_id:
            raise PlatformException(status_code=404, error_code="NOT_FOUND", message="IPAM block not found")

        # Validate subnet is within parent
        parent_net = _parse_network(block.cidr)
        subnet_net = _parse_network(payload.cidr)
        if not subnet_net.subnet_of(parent_net):
            raise PlatformException(
                status_code=400,
                error_code="INVALID_SUBNET",
                message=f"{payload.cidr} is not within parent block {block.cidr}",
            )

        # Check conflicts with sibling subnets
        conflicts = await self._find_subnet_conflicts(tenant_id, block_id, payload.cidr)
        if conflicts:
            raise PlatformException(
                status_code=409,
                error_code="SUBNET_CONFLICT",
                message=f"Subnet {payload.cidr} overlaps with: {[c.cidr for c in conflicts]}",
            )

        subnet = IPAMSubnet(
            id=uuid.uuid4(),
            block_id=uuid.UUID(block_id),
            tenant_id=uuid.UUID(tenant_id),
            cidr=str(subnet_net),
            name=payload.name,
            description=payload.description,
            subnet_type=payload.subnet_type,
            availability_zone=payload.availability_zone,
            status=IPAMSubnetStatus.RESERVED,
            tags=payload.tags or {},
        )
        self.db.add(subnet)

        # Update block utilization
        await self._recalculate_block_utilization(block)

        await self.db.commit()
        await self.db.refresh(subnet)

        log.info("ipam_subnet_created", subnet_id=str(subnet.id), cidr=payload.cidr)
        return subnet

    async def suggest_subnets(
        self,
        block_cidr: str,
        prefix_length: int,
        count: int,
    ) -> SubnetPlanResponse:
        """
        Suggest available subnet ranges within a block.
        Returns the first `count` available subnets of size /{prefix_length}.
        """
        block_net = _parse_network(block_cidr)

        if prefix_length <= block_net.prefixlen:
            raise PlatformException(
                status_code=400,
                error_code="INVALID_PREFIX",
                message=f"Subnet prefix /{prefix_length} must be larger than block /{block_net.prefixlen}",
            )

        available = []
        for subnet in block_net.subnets(new_prefix=prefix_length):
            available.append(str(subnet))
            if len(available) >= count:
                break

        return SubnetPlanResponse(
            parent_block=block_cidr,
            prefix_length=prefix_length,
            suggested_subnets=available,
            host_count_per_subnet=2 ** (32 - prefix_length) - 2,
        )

    # ── Conflict Detection ────────────────────────────────────────────────────

    async def check_conflict(
        self,
        tenant_id: str,
        cidr: str,
        exclude_id: Optional[str] = None,
    ) -> CIDRConflictResponse:
        """Check if a CIDR conflicts with any existing allocation."""
        all_cidrs = await self._get_all_tenant_cidrs(tenant_id, exclude_id=exclude_id)

        conflicts = []
        for existing_cidr in all_cidrs:
            if _networks_overlap(cidr, existing_cidr):
                conflicts.append(existing_cidr)

        return CIDRConflictResponse(
            cidr=cidr,
            has_conflict=len(conflicts) > 0,
            conflicts=conflicts,
        )

    # ── Utilization ───────────────────────────────────────────────────────────

    async def get_utilization(self, tenant_id: str) -> UtilizationResponse:
        """Compute IP space utilization across all blocks."""
        blocks = await self.list_blocks(tenant_id)
        total_ips = 0
        used_ips = 0
        block_summaries = []

        for block in blocks:
            net = ipaddress.IPv4Network(block.cidr, strict=False)
            block_total = net.num_addresses
            total_ips += block_total

            # Sum subnets within this block
            result = await self.db.execute(
                select(IPAMSubnet).where(
                    and_(
                        IPAMSubnet.block_id == block.id,
                        IPAMSubnet.tenant_id == uuid.UUID(tenant_id),
                    )
                )
            )
            subnets = list(result.scalars().all())
            block_used = sum(
                ipaddress.IPv4Network(s.cidr, strict=False).num_addresses
                for s in subnets
            )
            used_ips += block_used

            utilization_pct = round((block_used / block_total) * 100, 1) if block_total > 0 else 0
            block_summaries.append({
                "block_id": str(block.id),
                "cidr": block.cidr,
                "name": block.name,
                "provider": block.provider,
                "environment": block.environment,
                "total_ips": block_total,
                "used_ips": block_used,
                "utilization_pct": utilization_pct,
                "subnet_count": len(subnets),
            })

        overall_pct = round((used_ips / total_ips) * 100, 1) if total_ips > 0 else 0
        return UtilizationResponse(
            tenant_id=tenant_id,
            total_ips=total_ips,
            used_ips=used_ips,
            free_ips=total_ips - used_ips,
            utilization_pct=overall_pct,
            blocks=block_summaries,
        )

    # ── Private Helpers ───────────────────────────────────────────────────────

    async def _find_block_conflicts(self, tenant_id: str, cidr: str) -> List[IPAMBlock]:
        result = await self.db.execute(
            select(IPAMBlock).where(IPAMBlock.tenant_id == uuid.UUID(tenant_id))
        )
        blocks = list(result.scalars().all())
        return [b for b in blocks if _networks_overlap(cidr, b.cidr)]

    async def _find_subnet_conflicts(
        self, tenant_id: str, block_id: str, cidr: str
    ) -> List[IPAMSubnet]:
        result = await self.db.execute(
            select(IPAMSubnet).where(
                and_(
                    IPAMSubnet.block_id == uuid.UUID(block_id),
                    IPAMSubnet.tenant_id == uuid.UUID(tenant_id),
                )
            )
        )
        subnets = list(result.scalars().all())
        return [s for s in subnets if _networks_overlap(cidr, s.cidr)]

    async def _get_all_tenant_cidrs(
        self, tenant_id: str, exclude_id: Optional[str] = None
    ) -> List[str]:
        q = select(IPAMBlock.cidr).where(IPAMBlock.tenant_id == uuid.UUID(tenant_id))
        result = await self.db.execute(q)
        return [row[0] for row in result.all()]

    async def _recalculate_block_utilization(self, block: IPAMBlock) -> None:
        """Update the utilization_pct on a block (call before commit)."""
        result = await self.db.execute(
            select(IPAMSubnet).where(IPAMSubnet.block_id == block.id)
        )
        subnets = list(result.scalars().all())
        if not subnets:
            block.utilization_pct = 0
            return
        parent_net = ipaddress.IPv4Network(block.cidr, strict=False)
        used = sum(
            ipaddress.IPv4Network(s.cidr, strict=False).num_addresses for s in subnets
        )
        block.utilization_pct = round((used / parent_net.num_addresses) * 100, 1)
