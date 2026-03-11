"""
IPAM SQLAlchemy Models
"""
import uuid
from enum import Enum as PyEnum

from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


def gen_uuid():
    return uuid.uuid4()


class TimestampMixin:
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class IPAMBlockStatus(str, PyEnum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    RESERVED = "reserved"


class IPAMSubnetStatus(str, PyEnum):
    AVAILABLE = "available"
    RESERVED = "reserved"
    ALLOCATED = "allocated"
    DEPRECATED = "deprecated"


class IPAMBlock(Base, TimestampMixin):
    """Top-level IP supernet block. e.g. 10.0.0.0/8 for a cloud region."""
    __tablename__ = "ipam_blocks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    cidr = Column(String(20), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    provider = Column(String(50), nullable=False)   # aws | azure | gcp
    region = Column(String(100), nullable=False)
    environment = Column(String(50), nullable=False)
    status = Column(Enum(IPAMBlockStatus), nullable=False, default=IPAMBlockStatus.ACTIVE)
    utilization_pct = Column(Integer, nullable=True, default=0)
    tags = Column(JSONB, nullable=False, default=dict)

    subnets = relationship("IPAMSubnet", back_populates="block", cascade="all, delete-orphan")


class IPAMSubnet(Base, TimestampMixin):
    """Subnet carved from a parent block."""
    __tablename__ = "ipam_subnets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    block_id = Column(UUID(as_uuid=True), ForeignKey("ipam_blocks.id"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    cidr = Column(String(20), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    subnet_type = Column(String(50), nullable=False, default="private")  # public | private | transit
    availability_zone = Column(String(100), nullable=True)
    status = Column(Enum(IPAMSubnetStatus), nullable=False, default=IPAMSubnetStatus.RESERVED)
    cloud_resource_id = Column(String(500), nullable=True)  # Cloud native subnet ID when deployed
    tags = Column(JSONB, nullable=False, default=dict)

    block = relationship("IPAMBlock", back_populates="subnets")
    allocations = relationship("IPAMAllocation", back_populates="subnet", cascade="all, delete-orphan")


class IPAMAllocation(Base, TimestampMixin):
    """Individual IP allocation within a subnet (for host tracking)."""
    __tablename__ = "ipam_allocations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    subnet_id = Column(UUID(as_uuid=True), ForeignKey("ipam_subnets.id"), nullable=False, index=True)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    ip_address = Column(String(45), nullable=False)  # IPv6 compatible
    hostname = Column(String(255), nullable=True)
    purpose = Column(String(255), nullable=True)
    resource_id = Column(String(500), nullable=True)  # Cloud resource using this IP
    allocated_at = Column(DateTime(timezone=True), server_default=func.now())
    released_at = Column(DateTime(timezone=True), nullable=True)

    subnet = relationship("IPAMSubnet", back_populates="allocations")
