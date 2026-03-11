"""Self-Service Cloud Resource Provisioning API"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import CurrentUser, get_current_user, get_db, require_roles
from app.schemas.provisioning_schemas import (
    ProvisioningApproveRequest,
    ProvisioningRequestCreate,
    ProvisioningRequestResponse,
    TerraformPreviewResponse,
)
from app.services.provisioning_service import ProvisioningService, COMPLIANCE_NOTES

router = APIRouter(prefix="/provisioning", tags=["Self-Service Provisioning"])

RESOURCE_FORM_SCHEMAS: List[dict] = [
    {
        "resource_type": "aws_vpc",
        "display_name": "AWS VPC",
        "description": "Create an AWS Virtual Private Cloud with CIS-compliant defaults",
        "provider": "aws",
        "compliance_hints": COMPLIANCE_NOTES.get("aws_vpc", []),
        "fields": [
            {
                "name": "cidr_block",
                "label": "CIDR Block",
                "type": "text",
                "required": True,
                "placeholder": "10.0.0.0/16",
                "validation": r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$",
                "help_text": "IPv4 CIDR block for the VPC. Use RFC 1918 private ranges.",
                "enterprise_guidance": "For production, use /16 to allow 65,536 IPs. Coordinate with network team to avoid on-premises conflicts.",
                "compliance_hint": "CIS AWS 1.5 §3.x: CIDR should support at least 3 AZs. Avoid /8 supernets in production.",
            },
            {
                "name": "region",
                "label": "AWS Region",
                "type": "select",
                "required": True,
                "options": ["us-east-1", "us-west-2", "eu-west-1", "eu-central-1", "ap-southeast-1"],
                "help_text": "AWS region where the VPC will be created.",
                "enterprise_guidance": "Choose a region satisfying your data residency requirements (GDPR, data sovereignty).",
                "compliance_hint": "Ensure the selected region is on the approved list in your cloud governance policy.",
            },
            {
                "name": "public_subnet_count",
                "label": "Public Subnet Count",
                "type": "number",
                "required": False,
                "default": 1,
                "min": 0,
                "max": 3,
                "help_text": "Number of public subnets with Internet Gateway access.",
                "enterprise_guidance": "Minimize public subnets. Use NAT Gateways for outbound internet from private subnets.",
                "compliance_hint": "CIS 4.x: Limit internet-facing resources. Production workloads use private subnets.",
            },
        ],
    },
    {
        "resource_type": "aws_ec2_instance",
        "display_name": "AWS EC2 Instance",
        "description": "CIS-hardened EC2 instance with SSM access, no SSH",
        "provider": "aws",
        "compliance_hints": COMPLIANCE_NOTES.get("aws_ec2_instance", []),
        "fields": [
            {
                "name": "ami_id",
                "label": "AMI ID",
                "type": "text",
                "required": True,
                "placeholder": "ami-0abcdef1234567890",
                "help_text": "Amazon Machine Image ID. Use AutoCloud Golden Images for CIS-hardened AMIs.",
                "enterprise_guidance": "Always use approved Golden Images from the AutoCloud catalog. No marketplace images without security review.",
                "compliance_hint": "CIS AWS: Use hardened AMIs with latest patches. Verify CIS benchmark score > 80.",
            },
            {
                "name": "instance_type",
                "label": "Instance Type",
                "type": "select",
                "required": True,
                "options": ["t3.small", "t3.medium", "t3.large", "m5.large", "m5.xlarge", "c5.large"],
                "help_text": "EC2 instance type. Right-size for workload.",
                "enterprise_guidance": "Use Compute Savings Plans for predictable workloads. Prefer auto-scaling over over-provisioned instances.",
                "compliance_hint": "FinOps: Tag with CostCenter and review monthly.",
            },
            {
                "name": "vpc_id",
                "label": "VPC ID",
                "type": "text",
                "required": True,
                "help_text": "The VPC where this instance will be placed.",
                "enterprise_guidance": "Instance must be in an AutoCloud-managed VPC with flow logs enabled.",
                "compliance_hint": "NIST SC-7: Instance must not be placed in the default VPC.",
            },
            {
                "name": "subnet_id",
                "label": "Subnet ID",
                "type": "text",
                "required": True,
                "help_text": "Target private subnet ID.",
                "enterprise_guidance": "Production instances must be in private subnets only.",
                "compliance_hint": "CIS 4.1: No public IP. Use SSM Session Manager — no port 22 open.",
            },
            {
                "name": "root_volume_size",
                "label": "Root Volume Size (GB)",
                "type": "number",
                "required": True,
                "default": 50,
                "min": 20,
                "max": 500,
                "help_text": "Size of the root EBS volume in GB.",
                "enterprise_guidance": "Provision 20% headroom. Use separate data volumes for application data.",
                "compliance_hint": "CIS 2.2.1: All EBS volumes will be encrypted with KMS automatically.",
            },
        ],
    },
    {
        "resource_type": "aws_s3_bucket",
        "display_name": "AWS S3 Bucket",
        "description": "Secure S3 bucket with encryption, versioning, and access controls",
        "provider": "aws",
        "compliance_hints": COMPLIANCE_NOTES.get("aws_s3_bucket", []),
        "fields": [
            {
                "name": "bucket_name",
                "label": "Bucket Name",
                "type": "text",
                "required": True,
                "validation": r"^[a-z0-9][a-z0-9\-]{1,61}[a-z0-9]$",
                "placeholder": "mycompany-env-purpose",
                "help_text": "Globally unique bucket name (3-63 chars, lowercase, hyphens only).",
                "enterprise_guidance": "Follow naming: {company}-{environment}-{purpose}. Example: acme-prod-audit-logs.",
                "compliance_hint": "CIS 2.1.1: Public access will be blocked automatically. No public hosting without review.",
            },
            {
                "name": "region",
                "label": "AWS Region",
                "type": "select",
                "required": True,
                "options": ["us-east-1", "us-west-2", "eu-west-1", "eu-central-1"],
                "help_text": "Region where the bucket will be created.",
                "enterprise_guidance": "Match region to data classification requirements for data residency compliance.",
                "compliance_hint": "GDPR: Ensure region satisfies applicable data regulations.",
            },
            {
                "name": "logging_bucket",
                "label": "Access Log Target Bucket",
                "type": "text",
                "required": True,
                "help_text": "Bucket name where S3 access logs will be sent.",
                "enterprise_guidance": "Use the central security logging bucket. Contact platform team for the correct name.",
                "compliance_hint": "CIS 2.6 / NIST AU-12: Server access logging is mandatory for production buckets.",
            },
        ],
    },
    {
        "resource_type": "azurerm_virtual_network",
        "display_name": "Azure Virtual Network",
        "description": "Azure VNet with NSG and optional DDoS protection",
        "provider": "azure",
        "compliance_hints": COMPLIANCE_NOTES.get("azurerm_virtual_network", []),
        "fields": [
            {
                "name": "resource_group",
                "label": "Resource Group",
                "type": "text",
                "required": True,
                "help_text": "Existing Azure Resource Group name.",
                "enterprise_guidance": "Resource groups pre-created by platform team with naming conventions and mandatory tags.",
                "compliance_hint": "CIS Azure: Resource groups must have: Environment, Owner, CostCenter tags.",
            },
            {
                "name": "cidr_block",
                "label": "Address Space (CIDR)",
                "type": "text",
                "required": True,
                "placeholder": "10.1.0.0/16",
                "help_text": "IPv4 address space for the VNet.",
                "enterprise_guidance": "Coordinate with network team to avoid CIDR conflicts. Use AutoCloud IPAM checker first.",
                "compliance_hint": "CIS Azure 6.x: VNet requires NSG. Flow logs mandatory with 365-day retention.",
            },
            {
                "name": "storage_account_id",
                "label": "Storage Account ID (Flow Logs)",
                "type": "text",
                "required": True,
                "help_text": "Resource ID of storage account for NSG flow log retention.",
                "enterprise_guidance": "Use the central security storage account. Contact SecOps for the correct resource ID.",
                "compliance_hint": "CIS Azure 6.5: NSG flow logs mandatory with 365-day retention.",
            },
        ],
    },
]


@router.get("/resource-types", response_model=List[dict])
async def list_resource_types(
    provider: str = Query(None),
    current_user: CurrentUser = Depends(get_current_user),
):
    """List all supported resource types with UI form schemas."""
    schemas = RESOURCE_FORM_SCHEMAS
    if provider:
        schemas = [s for s in schemas if s["provider"] == provider]
    return schemas


@router.get("/resource-types/{resource_type}", response_model=dict)
async def get_resource_type_schema(
    resource_type: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    """Get the form schema for a specific resource type."""
    schema = next((s for s in RESOURCE_FORM_SCHEMAS if s["resource_type"] == resource_type), None)
    if not schema:
        raise HTTPException(status_code=404, detail=f"Resource type '{resource_type}' not supported")
    return schema


@router.post("/preview", response_model=TerraformPreviewResponse)
async def preview_terraform(
    payload: ProvisioningRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Preview generated Terraform code — no state change."""
    svc = ProvisioningService(db)
    return await svc.preview_terraform(payload)


@router.post("/requests", response_model=ProvisioningRequestResponse, status_code=201)
async def create_provisioning_request(
    payload: ProvisioningRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    """Submit a self-service provisioning request."""
    svc = ProvisioningService(db)
    return await svc.create_request(
        tenant_id=str(current_user.tenant_id),
        user_id=str(current_user.id),
        user_roles=current_user.roles,
        payload=payload,
    )


@router.post("/requests/{request_id}/approve", response_model=ProvisioningRequestResponse)
async def approve_request(
    request_id: UUID,
    payload: ProvisioningApproveRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(require_roles(["platform_admin", "cloud_admin"])),
):
    """Approve or reject a provisioning request."""
    from app.models.provisioning_models import ProvisioningRequest, ProvisioningStatus
    from datetime import datetime, timezone

    req = await db.get(ProvisioningRequest, request_id)
    if not req or str(req.tenant_id) != str(current_user.tenant_id):
        raise HTTPException(status_code=404, detail="Request not found")

    if payload.approved:
        req.status = ProvisioningStatus.QUEUED
        req.approved_by = current_user.id
        req.approved_at = datetime.now(timezone.utc)
    else:
        req.status = ProvisioningStatus.FAILED
        req.error_message = f"Rejected: {payload.comment}"

    await db.commit()
    await db.refresh(req)

    return ProvisioningRequestResponse(
        id=req.id,
        resource_type=req.resource_type,
        resource_name=req.resource_name,
        environment=req.environment,
        provider=req.provider,
        status=req.status,
        requires_approval=req.requires_approval,
        terraform_code=req.terraform_code,
        opa_result=req.opa_result,
        created_at=req.created_at,
    )
