"""IPAM Pydantic Schemas"""
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class PlatformBaseModel(BaseModel):
    model_config = {"from_attributes": True, "str_strip_whitespace": True}


class IPAMBlockCreate(PlatformBaseModel):
    cidr: str = Field(pattern=r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$")
    name: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    provider: str = Field(pattern=r"^(aws|azure|gcp)$")
    region: str
    environment: str = Field(pattern=r"^(production|staging|development|sandbox)$")
    tags: Optional[Dict[str, str]] = None


class IPAMBlockResponse(PlatformBaseModel):
    id: UUID
    cidr: str
    name: str
    description: Optional[str]
    provider: str
    region: str
    environment: str
    status: str
    utilization_pct: Optional[int]
    tags: Dict[str, Any]


class IPAMSubnetCreate(PlatformBaseModel):
    cidr: str = Field(pattern=r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$")
    name: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    subnet_type: str = Field(default="private", pattern=r"^(public|private|transit)$")
    availability_zone: Optional[str] = None
    tags: Optional[Dict[str, str]] = None


class IPAMSubnetResponse(PlatformBaseModel):
    id: UUID
    block_id: UUID
    cidr: str
    name: str
    subnet_type: str
    availability_zone: Optional[str]
    status: str
    cloud_resource_id: Optional[str]
    tags: Dict[str, Any]


class IPAMAllocationCreate(PlatformBaseModel):
    """Create an IP allocation within a subnet."""
    subnet_id: UUID
    ip_address: Optional[str] = None          # None = auto-assign next available
    hostname: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None
    resource_type: Optional[str] = None       # e.g. "ec2", "vm", "container"
    resource_id: Optional[str] = None         # Cloud resource identifier
    tags: Optional[Dict[str, str]] = None


class IPAMAllocationResponse(PlatformBaseModel):
    id: UUID
    subnet_id: UUID
    ip_address: str
    hostname: Optional[str]
    description: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    status: str
    tags: Dict[str, Any]


class CIDRConflictResponse(PlatformBaseModel):
    cidr: str
    has_conflict: bool
    conflicts: List[str]


class SubnetPlanResponse(PlatformBaseModel):
    parent_block: str
    prefix_length: int
    suggested_subnets: List[str]
    host_count_per_subnet: int


class UtilizationResponse(PlatformBaseModel):
    tenant_id: str
    total_ips: int
    used_ips: int
    free_ips: int
    utilization_pct: float
    blocks: List[Dict[str, Any]]
