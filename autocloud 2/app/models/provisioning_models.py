"""Provisioning SQLAlchemy Models"""
import uuid
from enum import Enum as PyEnum

from sqlalchemy import Boolean, Column, DateTime, Enum, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from app.db.base import Base


def gen_uuid():
    return uuid.uuid4()


class ProvisioningStatus(str, PyEnum):
    PENDING_APPROVAL = "pending_approval"
    QUEUED = "queued"
    PLANNING = "planning"
    PLAN_FAILED = "plan_failed"
    AWAITING_APPLY = "awaiting_apply"
    APPLYING = "applying"
    APPLIED = "applied"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    DESTROYED = "destroyed"


class ResourceType(str, PyEnum):
    AWS_VPC = "aws_vpc"
    AWS_EC2_INSTANCE = "aws_ec2_instance"
    AWS_S3_BUCKET = "aws_s3_bucket"
    AZURERM_VIRTUAL_NETWORK = "azurerm_virtual_network"
    AZURERM_SUBNET = "azurerm_subnet"
    AZURERM_VIRTUAL_MACHINE = "azurerm_virtual_machine"
    GOOGLE_COMPUTE_NETWORK = "google_compute_network"
    GOOGLE_COMPUTE_INSTANCE = "google_compute_instance"


class ProvisioningRequest(Base):
    __tablename__ = "provisioning_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    requested_by = Column(UUID(as_uuid=True), nullable=False)
    approved_by = Column(UUID(as_uuid=True), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)

    resource_type = Column(String(100), nullable=False)
    resource_name = Column(String(255), nullable=False)
    environment = Column(String(50), nullable=False)
    provider = Column(String(50), nullable=False)

    config = Column(JSONB, nullable=False, default=dict)
    tags = Column(JSONB, nullable=False, default=dict)

    terraform_code = Column(Text, nullable=True)
    terraform_hash = Column(String(64), nullable=True)
    terraform_plan_output = Column(Text, nullable=True)
    terraform_apply_output = Column(Text, nullable=True)
    terraform_state_key = Column(String(500), nullable=True)

    status = Column(Enum(ProvisioningStatus), nullable=False, default=ProvisioningStatus.QUEUED)
    requires_approval = Column(Boolean, nullable=False, default=True)
    opa_result = Column(JSONB, nullable=True)
    pipeline_id = Column(UUID(as_uuid=True), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
