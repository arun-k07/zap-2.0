"""Provisioning Pydantic Schemas"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class PlatformBaseModel(BaseModel):
    model_config = {"from_attributes": True, "str_strip_whitespace": True}


class ProvisioningRequestCreate(PlatformBaseModel):
    resource_type: str = Field(
        description="Terraform resource type, e.g. aws_vpc",
        examples=["aws_vpc", "aws_ec2_instance", "aws_s3_bucket", "azurerm_virtual_network"],
    )
    resource_name: str = Field(min_length=3, max_length=255, pattern=r"^[a-z0-9\-_]+$")
    environment: str = Field(pattern=r"^(production|staging|development|sandbox)$")
    provider: str = Field(pattern=r"^(aws|azure|gcp)$")
    config: Dict[str, Any] = Field(description="Resource-specific configuration")
    tags: Optional[Dict[str, str]] = Field(default_factory=dict)


class ProvisioningRequestResponse(PlatformBaseModel):
    id: UUID
    resource_type: str
    resource_name: str
    environment: str
    provider: str
    status: str
    requires_approval: bool
    terraform_code: Optional[str]
    opa_result: Optional[Dict[str, Any]]
    created_at: datetime


class TerraformPreviewResponse(PlatformBaseModel):
    resource_type: str
    terraform_code: str
    compliance_notes: List[str]


class ProvisioningApproveRequest(PlatformBaseModel):
    approved: bool
    comment: Optional[str] = Field(None, max_length=2000)


class ResourceTypeFormSchema(PlatformBaseModel):
    """Describes the UI form schema for a resource type."""
    resource_type: str
    display_name: str
    description: str
    provider: str
    fields: List[Dict[str, Any]]
    compliance_hints: List[str]
