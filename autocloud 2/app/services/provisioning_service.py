"""
app/services/provisioning_service.py — Self-Service Cloud Resource Provisioning

Handles the full provisioning workflow:
  1. Validate user request via OPA
  2. Generate Terraform code
  3. Run Terraform validation (plan)
  4. Submit for approval (if required)
  5. Apply via CI/CD pipeline
  6. Track state and support rollback
"""

import json
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import PlatformException
from app.models.provisioning_models import ProvisioningRequest, ProvisioningStatus, ResourceType
from app.schemas.provisioning_schemas import (
    ProvisioningRequestCreate,
    ProvisioningRequestResponse,
    TerraformPreviewResponse,
)
from app.services.opa_service import OPAService
from app.services.terraform_engine import TerraformGenerationEngine

log = structlog.get_logger(__name__)

# ── Terraform Template Builders ───────────────────────────────────────────────

TERRAFORM_TEMPLATES: Dict[str, str] = {

    # ── AWS VPC ──────────────────────────────────────────────────────────────
    "aws_vpc": """
# ============================================================
# AutoCloud Generated — AWS VPC
# Generated: {timestamp}
# Compliance: CIS AWS 1.5, NIST SC-7, SOC2 CC6.6
# ============================================================

terraform {{
  required_version = ">= 1.6.0"
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }}
  }}
  backend "s3" {{
    bucket         = "{state_bucket}"
    key            = "{state_key}"
    region         = "{region}"
    encrypt        = true
    kms_key_id     = "{kms_key_id}"
    dynamodb_table = "autocloud-tfstate-lock"
  }}
}}

provider "aws" {{
  region = "{region}"
  default_tags {{
    tags = {{
      ManagedBy     = "AutoCloud"
      Environment   = "{environment}"
      Owner         = "{owner}"
      CostCenter    = "{cost_center}"
      BusinessUnit  = "{business_unit}"
      Compliance    = "CIS-AWS-1.5"
    }}
  }}
}}

# ── VPC — CIS 3.x, NIST SC-7 ─────────────────────────────────────────────────
resource "aws_vpc" "main" {{
  cidr_block           = "{cidr_block}"
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = {{
    Name = "{name}"
  }}
}}

# ── Flow Logs — CIS 2.9, NIST AU-12 ─────────────────────────────────────────
resource "aws_flow_log" "main" {{
  vpc_id          = aws_vpc.main.id
  traffic_type    = "ALL"
  iam_role_arn    = aws_iam_role.flow_log.arn
  log_destination = aws_cloudwatch_log_group.flow_log.arn

  tags = {{ Name = "{name}-flow-logs" }}
}}

resource "aws_cloudwatch_log_group" "flow_log" {{
  name              = "/autocloud/{environment}/{name}/vpc-flow-logs"
  retention_in_days = 365  # NIST AU-11: 1 year minimum
  kms_key_id        = aws_kms_key.log_encryption.arn
}}

resource "aws_iam_role" "flow_log" {{
  name = "{name}-flow-log-role"

  assume_role_policy = jsonencode({{
    Version = "2012-10-17"
    Statement = [{{
      Effect    = "Allow"
      Principal = {{ Service = "vpc-flow-logs.amazonaws.com" }}
      Action    = "sts:AssumeRole"
    }}]
  }})
}}

resource "aws_iam_role_policy" "flow_log" {{
  name   = "{name}-flow-log-policy"
  role   = aws_iam_role.flow_log.id

  policy = jsonencode({{
    Version = "2012-10-17"
    Statement = [{{
      Effect = "Allow"
      Action = [
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogGroups",
        "logs:DescribeLogStreams"
      ]
      Resource = "*"
    }}]
  }})
}}

# ── KMS Key for log encryption — CIS 2.8, NIST SC-12 ────────────────────────
resource "aws_kms_key" "log_encryption" {{
  description             = "AutoCloud VPC flow log encryption key"
  deletion_window_in_days = 30
  enable_key_rotation     = true  # CIS 2.8

  tags = {{ Name = "{name}-log-key" }}
}}

# ── Internet Gateway (if public subnets requested) ───────────────────────────
resource "aws_internet_gateway" "main" {{
  count  = {public_subnet_count} > 0 ? 1 : 0
  vpc_id = aws_vpc.main.id
  tags   = {{ Name = "{name}-igw" }}
}}

# ── Outputs ───────────────────────────────────────────────────────────────────
output "vpc_id" {{
  description = "The VPC ID"
  value       = aws_vpc.main.id
}}

output "vpc_cidr" {{
  description = "The VPC CIDR block"
  value       = aws_vpc.main.cidr_block
}}
""",

    # ── AWS EC2 Instance ─────────────────────────────────────────────────────
    "aws_ec2_instance": """
# ============================================================
# AutoCloud Generated — AWS EC2 Instance (CIS Hardened)
# Generated: {timestamp}
# Compliance: CIS AWS 1.5, CIS Benchmark L2, NIST AC-3
# ============================================================

terraform {{
  required_version = ">= 1.6.0"
  required_providers {{
    aws = {{ source = "hashicorp/aws", version = "~> 5.0" }}
  }}
  backend "s3" {{
    bucket         = "{state_bucket}"
    key            = "{state_key}"
    region         = "{region}"
    encrypt        = true
    kms_key_id     = "{kms_key_id}"
    dynamodb_table = "autocloud-tfstate-lock"
  }}
}}

provider "aws" {{
  region = "{region}"
}}

# ── Security Group — CIS 4.x: No open 0.0.0.0/0 ingress ─────────────────────
resource "aws_security_group" "instance" {{
  name        = "{name}-sg"
  description = "AutoCloud managed — {name} instance security group"
  vpc_id      = "{vpc_id}"

  # No ingress from 0.0.0.0/0 — CIS 4.1, 4.2
  # SSH via SSM Session Manager only — no port 22 open

  egress {{
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTPS egress for SSM and patch management"
  }}

  tags = {{
    Name        = "{name}-sg"
    Environment = "{environment}"
    ManagedBy   = "AutoCloud"
  }}
}}

# ── IAM Role for EC2 with SSM access — NIST AC-3, IA-3 ──────────────────────
resource "aws_iam_role" "instance" {{
  name = "{name}-instance-role"

  assume_role_policy = jsonencode({{
    Version = "2012-10-17"
    Statement = [{{
      Effect    = "Allow"
      Principal = {{ Service = "ec2.amazonaws.com" }}
      Action    = "sts:AssumeRole"
    }}]
  }})
}}

resource "aws_iam_role_policy_attachment" "ssm" {{
  role       = aws_iam_role.instance.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}}

resource "aws_iam_instance_profile" "instance" {{
  name = "{name}-profile"
  role = aws_iam_role.instance.name
}}

# ── EBS Encrypted Root Volume — CIS 2.2.1, NIST SC-28 ───────────────────────
resource "aws_instance" "main" {{
  ami                    = "{ami_id}"
  instance_type          = "{instance_type}"
  subnet_id              = "{subnet_id}"
  vpc_security_group_ids = [aws_security_group.instance.id]
  iam_instance_profile   = aws_iam_instance_profile.instance.name

  # No public IP — NIST SC-7
  associate_public_ip_address = false

  # IMDSv2 only — CIS 2.6.1
  metadata_options {{
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }}

  root_block_device {{
    encrypted   = true
    kms_key_id  = "{kms_key_id}"
    volume_type = "gp3"
    volume_size = {root_volume_size}

    tags = {{
      Name      = "{name}-root"
      ManagedBy = "AutoCloud"
    }}
  }}

  tags = {{
    Name        = "{name}"
    Environment = "{environment}"
    Owner       = "{owner}"
    CostCenter  = "{cost_center}"
    ManagedBy   = "AutoCloud"
  }}
}}

output "instance_id" {{ value = aws_instance.main.id }}
output "private_ip"  {{ value = aws_instance.main.private_ip }}
""",

    # ── AWS S3 Bucket ────────────────────────────────────────────────────────
    "aws_s3_bucket": """
# ============================================================
# AutoCloud Generated — AWS S3 Bucket (CIS Hardened)
# Generated: {timestamp}
# Compliance: CIS 2.1.1, 2.1.2, 2.1.5, NIST SC-28
# ============================================================

terraform {{
  required_version = ">= 1.6.0"
  required_providers {{
    aws = {{ source = "hashicorp/aws", version = "~> 5.0" }}
  }}
  backend "s3" {{
    bucket         = "{state_bucket}"
    key            = "{state_key}"
    region         = "{region}"
    encrypt        = true
    kms_key_id     = "{kms_key_id}"
    dynamodb_table = "autocloud-tfstate-lock"
  }}
}}

provider "aws" {{ region = "{region}" }}

resource "aws_kms_key" "s3_encryption" {{
  description             = "{name} S3 encryption key"
  deletion_window_in_days = 30
  enable_key_rotation     = true  # CIS 2.8
}}

resource "aws_s3_bucket" "main" {{
  bucket = "{bucket_name}"
  tags = {{
    Name        = "{name}"
    Environment = "{environment}"
    ManagedBy   = "AutoCloud"
    Owner       = "{owner}"
    CostCenter  = "{cost_center}"
  }}
}}

# Block all public access — CIS 2.1.1
resource "aws_s3_bucket_public_access_block" "main" {{
  bucket                  = aws_s3_bucket.main.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}}

# Server-side encryption — CIS 2.1.5, NIST SC-28
resource "aws_s3_bucket_server_side_encryption_configuration" "main" {{
  bucket = aws_s3_bucket.main.id
  rule {{
    apply_server_side_encryption_by_default {{
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.s3_encryption.arn
    }}
    bucket_key_enabled = true
  }}
}}

# Versioning — CIS 2.1.3
resource "aws_s3_bucket_versioning" "main" {{
  bucket = aws_s3_bucket.main.id
  versioning_configuration {{ status = "Enabled" }}
}}

# Access logging — CIS 2.6, NIST AU-12
resource "aws_s3_bucket_logging" "main" {{
  bucket        = aws_s3_bucket.main.id
  target_bucket = "{logging_bucket}"
  target_prefix = "{name}/access-logs/"
}}

output "bucket_id"  {{ value = aws_s3_bucket.main.id }}
output "bucket_arn" {{ value = aws_s3_bucket.main.arn }}
""",

    # ── Azure VNet ────────────────────────────────────────────────────────────
    "azurerm_virtual_network": """
# ============================================================
# AutoCloud Generated — Azure Virtual Network
# Generated: {timestamp}
# Compliance: CIS Azure 1.5, NIST SC-7
# ============================================================

terraform {{
  required_version = ">= 1.6.0"
  required_providers {{
    azurerm = {{
      source  = "hashicorp/azurerm"
      version = "~> 3.100"
    }}
  }}
  backend "azurerm" {{
    resource_group_name  = "{state_resource_group}"
    storage_account_name = "{state_storage_account}"
    container_name       = "tfstate"
    key                  = "{state_key}"
  }}
}}

provider "azurerm" {{
  features {{
    key_vault {{
      purge_soft_delete_on_destroy = false
      recover_soft_deleted_key_vaults = true
    }}
  }}
}}

data "azurerm_resource_group" "main" {{
  name = "{resource_group}"
}}

# ── Virtual Network — CIS 6.x, NIST SC-7 ────────────────────────────────────
resource "azurerm_virtual_network" "main" {{
  name                = "{name}"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
  address_space       = ["{cidr_block}"]

  tags = {{
    Environment = "{environment}"
    ManagedBy   = "AutoCloud"
    Owner       = "{owner}"
    CostCenter  = "{cost_center}"
  }}
}}

# ── DDoS Protection — CIS 6.4 ───────────────────────────────────────────────
resource "azurerm_network_ddos_protection_plan" "main" {{
  count               = "{environment}" == "production" ? 1 : 0
  name                = "{name}-ddos"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name
}}

# ── Network Watcher Flow Logs — CIS 6.5, NIST AU-12 ─────────────────────────
resource "azurerm_network_watcher_flow_log" "main" {{
  network_watcher_name = "NetworkWatcher_{location}"
  resource_group_name  = "NetworkWatcherRG"
  name                 = "{name}-flow-log"
  network_security_group_id = azurerm_network_security_group.default.id
  storage_account_id        = "{storage_account_id}"
  enabled                   = true

  retention_policy {{
    enabled = true
    days    = 365
  }}
}}

resource "azurerm_network_security_group" "default" {{
  name                = "{name}-nsg"
  location            = data.azurerm_resource_group.main.location
  resource_group_name = data.azurerm_resource_group.main.name

  tags = {{ ManagedBy = "AutoCloud" }}
}}

output "vnet_id"       {{ value = azurerm_virtual_network.main.id }}
output "vnet_name"     {{ value = azurerm_virtual_network.main.name }}
output "address_space" {{ value = azurerm_virtual_network.main.address_space }}
""",
}


class ProvisioningService:
    """Self-service cloud resource provisioning engine."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.opa = OPAService()
        self.tf_engine = TerraformGenerationEngine()

    async def create_request(
        self,
        tenant_id: str,
        user_id: str,
        user_roles: List[str],
        payload: ProvisioningRequestCreate,
    ) -> ProvisioningRequestResponse:
        """
        Validate and create a provisioning request.
        Runs OPA policy check, generates Terraform preview.
        """
        # OPA policy check
        opa_result = await self.opa.check_resource_provisioning(
            resource_type=payload.resource_type,
            config=payload.config,
            environment=payload.environment,
            user_roles=user_roles,
        )

        if not opa_result["allowed"]:
            raise PlatformException(
                status_code=403,
                error_code="PROVISIONING_DENIED",
                message=f"Policy denied: {opa_result['violations']}",
            )

        # Generate Terraform
        tf_code = self._generate_terraform(payload)
        tf_hash = _sha256(tf_code)

        # Determine if approval required
        requires_approval = (
            payload.environment == "production"
            or "admin" not in user_roles
        )

        req = ProvisioningRequest(
            id=uuid.uuid4(),
            tenant_id=uuid.UUID(tenant_id),
            requested_by=uuid.UUID(user_id),
            resource_type=payload.resource_type,
            resource_name=payload.resource_name,
            environment=payload.environment,
            provider=payload.provider,
            config=payload.config,
            tags=payload.tags or {},
            terraform_code=tf_code,
            terraform_hash=tf_hash,
            status=ProvisioningStatus.PENDING_APPROVAL if requires_approval else ProvisioningStatus.QUEUED,
            requires_approval=requires_approval,
            opa_result=opa_result,
        )

        self.db.add(req)
        await self.db.commit()
        await self.db.refresh(req)

        log.info(
            "provisioning_request_created",
            request_id=str(req.id),
            resource_type=payload.resource_type,
            environment=payload.environment,
            requires_approval=requires_approval,
        )

        return _to_response(req)

    async def preview_terraform(
        self,
        payload: ProvisioningRequestCreate,
    ) -> TerraformPreviewResponse:
        """Return generated Terraform code for preview — no DB write."""
        tf_code = self._generate_terraform(payload)
        return TerraformPreviewResponse(
            resource_type=payload.resource_type,
            terraform_code=tf_code,
            compliance_notes=COMPLIANCE_NOTES.get(payload.resource_type, []),
        )

    def _generate_terraform(self, payload: ProvisioningRequestCreate) -> str:
        """Render Terraform template for the requested resource type."""
        template = TERRAFORM_TEMPLATES.get(payload.resource_type)
        if not template:
            raise PlatformException(
                status_code=400,
                error_code="UNSUPPORTED_RESOURCE",
                message=f"Resource type '{payload.resource_type}' is not yet supported",
            )

        ctx = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "environment": payload.environment,
            "region": payload.config.get("region", "us-east-1"),
            "name": payload.resource_name,
            "state_bucket": settings.TERRAFORM_BACKEND_BUCKET or "autocloud-tfstate",
            "state_key": f"{payload.environment}/{payload.provider}/{payload.resource_type}/{payload.resource_name}.tfstate",
            "kms_key_id": payload.config.get("kms_key_id", "alias/autocloud"),
            "owner": payload.tags.get("Owner", "autocloud") if payload.tags else "autocloud",
            "cost_center": payload.tags.get("CostCenter", "shared") if payload.tags else "shared",
            "business_unit": payload.tags.get("BusinessUnit", "platform") if payload.tags else "platform",
            **payload.config,
        }

        try:
            return template.format(**ctx)
        except KeyError as exc:
            raise PlatformException(
                status_code=400,
                error_code="MISSING_CONFIG_FIELD",
                message=f"Missing required config field: {exc}",
            )


COMPLIANCE_NOTES: Dict[str, List[str]] = {
    "aws_vpc": [
        "CIS AWS 1.5 §3.x — VPC flow logs enabled, ALL traffic captured",
        "CIS AWS 1.5 §2.8 — KMS key rotation enabled on log encryption key",
        "NIST 800-53 SC-7 — Boundary protection via VPC isolation",
        "NIST 800-53 AU-12 — Audit log generation via flow logs",
        "SOC 2 CC6.6 — Logical and physical access controls",
    ],
    "aws_ec2_instance": [
        "CIS AWS 1.5 §2.6.1 — IMDSv2 enforced (tokens required)",
        "CIS AWS 1.5 §2.2.1 — EBS volumes encrypted with KMS",
        "CIS AWS 1.5 §4.1/4.2 — No SSH port 22 open; SSM Session Manager used",
        "NIST 800-53 AC-3 — Least privilege IAM role with SSM only",
        "NIST 800-53 SC-28 — Encryption at rest on all volumes",
    ],
    "aws_s3_bucket": [
        "CIS AWS 1.5 §2.1.1 — All public access blocked",
        "CIS AWS 1.5 §2.1.3 — Versioning enabled",
        "CIS AWS 1.5 §2.1.5 — SSE-KMS encryption enforced",
        "CIS AWS 1.5 §2.6 — Access logging enabled",
        "NIST 800-53 SC-28 — Protection of data at rest",
    ],
    "azurerm_virtual_network": [
        "CIS Azure 1.5 §6.4 — DDoS protection plan (production only)",
        "CIS Azure 1.5 §6.5 — NSG flow logs retained 365 days",
        "NIST 800-53 SC-7 — Network segmentation via VNet/NSG",
    ],
}


def _sha256(content: str) -> str:
    import hashlib
    return hashlib.sha256(content.encode()).hexdigest()


def _to_response(req: ProvisioningRequest) -> ProvisioningRequestResponse:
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
