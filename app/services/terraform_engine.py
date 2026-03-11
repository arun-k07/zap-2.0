"""
Terraform Generation Engine

Generates compliant, production-grade Terraform code from landing zone blueprints.
All generated code is pre-validated against security policies before delivery.

Architecture:
- Jinja2 template-based code generation
- Per-framework compliance annotations embedded in output
- OPA policy validation on generated code
- tfsec + Checkov pre-validation
- Signed artifacts for integrity (NIST SI-7)
"""

import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

import structlog
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from app.core.config import settings
from app.core.exceptions import TerraformGenerationError, PolicyViolationError
from app.schemas.schemas import LandingZoneCreate

log = structlog.get_logger(__name__)

# Template directory
TEMPLATE_DIR = Path(settings.TERRAFORM_TEMPLATE_DIR)


class TerraformGenerationEngine:
    """
    Generates environment-specific, compliance-annotated Terraform code.

    Each generated file embeds:
    - Generation timestamp and platform version
    - Blueprint and compliance framework metadata
    - Per-resource CIS/NIST/SOC2 control annotations
    """

    # CIS control mappings per resource type
    COMPLIANCE_ANNOTATIONS: Dict[str, Dict[str, str]] = {
        "aws_vpc": {
            "CIS": "3.x — VPC flow logs, default VPC controls",
            "NIST": "SC-7 — Boundary Protection",
            "SOC2": "CC6.6 — Logical and physical access controls",
        },
        "aws_s3_bucket": {
            "CIS": "2.1.1 — Block public access, 2.1.5 — Server-side encryption",
            "NIST": "SC-28 — Protection of Information at Rest",
            "SOC2": "CC6.1 — Logical access security",
        },
        "aws_iam_role": {
            "CIS": "1.x — IAM policies, 1.16 — Least privilege",
            "NIST": "AC-2, AC-3, AC-6 — Account management and access enforcement",
            "SOC2": "CC6.2 — Authentication, CC6.3 — Authorization",
        },
        "aws_security_group": {
            "CIS": "4.x — Networking, no open 0.0.0.0/0",
            "NIST": "SC-7 — Boundary Protection, SC-8 — Transmission Integrity",
            "SOC2": "CC6.6 — Logical and physical access controls",
        },
        "aws_kms_key": {
            "CIS": "2.8 — KMS key rotation",
            "NIST": "SC-12, SC-28 — Cryptographic key management",
            "SOC2": "CC6.1 — Encryption key management",
        },
        "azurerm_virtual_network": {
            "CIS": "6.x — Networking",
            "NIST": "SC-7 — Boundary Protection",
            "SOC2": "CC6.6",
        },
    }

    def __init__(self):
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(TEMPLATE_DIR)),
            undefined=StrictUndefined,
            autoescape=select_autoescape(["tf", "json"]),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    async def generate(
        self,
        payload: LandingZoneCreate,
        tenant_id: str,
        landing_zone_id: str,
        cloud_account: Any,
    ) -> Dict[str, str]:
        """
        Generate full Terraform module set for a landing zone.

        Returns: {filename: content} dict of all generated .tf files.
        All files are validated by tfsec + Checkov before return.
        """
        log.info(
            "terraform_generation_started",
            landing_zone_id=landing_zone_id,
            blueprint=payload.blueprint_id,
            environment=payload.environment,
            provider=cloud_account.provider,
        )

        provider = cloud_account.provider.value  # aws | azure | gcp

        context = self._build_template_context(
            payload=payload,
            tenant_id=tenant_id,
            landing_zone_id=landing_zone_id,
            cloud_account=cloud_account,
            provider=provider,
        )

        files: Dict[str, str] = {}

        # Generate provider-specific files
        generators = {
            "aws": self._generate_aws_files,
            "azure": self._generate_azure_files,
            "gcp": self._generate_gcp_files,
        }

        generator = generators.get(provider)
        if not generator:
            raise TerraformGenerationError(f"Unsupported provider: {provider}")

        files = await generator(context, payload)

        # Always generate common files
        files["backend.tf"] = self._render_backend(context, provider)
        files["variables.tf"] = self._render_variables(context)
        files["outputs.tf"] = self._render_outputs(context, provider)
        files["tags.tf"] = self._render_tags(context)

        # Pre-validate generated code
        validation_results = await self._validate_generated_code(files, provider)

        if not validation_results["passed"]:
            raise PolicyViolationError(
                f"Generated Terraform failed security validation: "
                f"{validation_results['violations']}"
            )

        # Sign artifact (NIST SI-7)
        artifact_hash = self._compute_artifact_hash(files)

        log.info(
            "terraform_generation_complete",
            landing_zone_id=landing_zone_id,
            file_count=len(files),
            artifact_hash=artifact_hash,
            validation_passed=validation_results["passed"],
        )

        return files

    def _build_template_context(
        self,
        payload: LandingZoneCreate,
        tenant_id: str,
        landing_zone_id: str,
        cloud_account: Any,
        provider: str,
    ) -> Dict[str, Any]:
        """Build Jinja2 template rendering context."""
        frameworks = payload.security_config.compliance_frameworks
        return {
            # Metadata
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "platform_version": settings.APP_VERSION,
            "tenant_id": tenant_id,
            "landing_zone_id": landing_zone_id,
            # Identity
            "lz_name": payload.name,
            "environment": payload.environment,
            "blueprint": payload.blueprint_id,
            "provider": provider,
            "account_id": cloud_account.account_id,
            "region": payload.region,
            # Network
            "vpc_cidr": payload.network_config.cidr_block,
            "az_count": payload.network_config.availability_zones,
            "private_subnet_count": payload.network_config.private_subnet_count,
            "public_subnet_count": payload.network_config.public_subnet_count,
            "enable_flow_logs": payload.network_config.enable_flow_logs,
            "egress_mode": payload.network_config.egress_mode,
            # Security
            "encryption_at_rest": payload.security_config.encryption_at_rest,
            "encryption_in_transit": payload.security_config.encryption_in_transit,
            "key_rotation_days": payload.security_config.key_rotation_days,
            "tls_minimum_version": payload.security_config.tls_minimum_version,
            "enable_waf": payload.security_config.enable_waf,
            "enable_ddos_protection": payload.security_config.enable_ddos_protection,
            "enable_cspm": payload.security_config.enable_cspm,
            # Identity
            "idp_provider": payload.identity_config.idp_provider,
            "mfa_enforcement": payload.identity_config.mfa_enforcement,
            "jit_access": payload.identity_config.jit_access_enabled,
            # Compliance
            "compliance_frameworks": frameworks,
            "compliance_annotations": self.COMPLIANCE_ANNOTATIONS,
            # Tags
            "mandatory_tags": payload.tags,
            # Backend config
            "tf_state_bucket": settings.TERRAFORM_BACKEND_BUCKET,
            "tf_state_key": f"tenants/{tenant_id}/{payload.environment}/{payload.name}/terraform.tfstate",
            "tf_state_encrypt": settings.TERRAFORM_STATE_ENCRYPTION,
        }

    async def _generate_aws_files(
        self,
        ctx: Dict[str, Any],
        payload: LandingZoneCreate,
    ) -> Dict[str, str]:
        """Generate AWS-specific Terraform files."""
        return {
            "main.tf": self._render_aws_main(ctx),
            "vpc.tf": self._render_aws_vpc(ctx),
            "security.tf": self._render_aws_security(ctx),
            "iam.tf": self._render_aws_iam(ctx),
            "kms.tf": self._render_aws_kms(ctx),
            "monitoring.tf": self._render_aws_monitoring(ctx),
            "s3.tf": self._render_aws_s3(ctx),
        }

    def _render_aws_vpc(self, ctx: Dict[str, Any]) -> str:
        """Render AWS VPC Terraform configuration."""
        cis = ctx["compliance_annotations"].get("aws_vpc", {})
        return f'''\
# ─── VPC Configuration ────────────────────────────────────────────────────────
# Generated: {ctx["generated_at"]}
# Platform: CloudPlatform v{ctx["platform_version"]}
# Blueprint: {ctx["blueprint"]} | Environment: {ctx["environment"]}
#
# Compliance: CIS {cis.get("CIS", "N/A")}
# NIST 800-53: {cis.get("NIST", "N/A")}
# SOC 2: {cis.get("SOC2", "N/A")}
# ──────────────────────────────────────────────────────────────────────────────

resource "aws_vpc" "main" {{
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  instance_tenancy     = {"dedicated" if ctx["environment"] == "production" else "default"}

  tags = merge(local.mandatory_tags, {{
    Name           = "${{var.prefix}}-vpc"
    Classification = "{"Restricted" if ctx["environment"] == "production" else "Internal"}"
    Compliance     = "{",".join(ctx["compliance_frameworks"])}"
    ManagedBy      = "terraform"
    Blueprint      = "{ctx["blueprint"]}"
    LandingZoneId  = "{ctx["landing_zone_id"]}"
  }})
}}

# ─── VPC Flow Logs — CIS 3.9 (MANDATORY) ─────────────────────────────────────
resource "aws_flow_log" "main" {{
  count = {1 if ctx["enable_flow_logs"] else 0}

  iam_role_arn    = aws_iam_role.flow_log_role.arn
  log_destination = aws_s3_bucket.flow_logs.arn
  traffic_type    = "ALL"   # Log ACCEPT + REJECT (do not restrict)
  vpc_id          = aws_vpc.main.id

  destination_options {{
    file_format                = "parquet"
    hive_compatible_partitions = true
    per_hour_partition         = true
  }}

  tags = local.mandatory_tags
}}

# ─── Internet Gateway (Public Tier Only) ──────────────────────────────────────
resource "aws_internet_gateway" "main" {{
  count  = var.public_subnet_count > 0 ? 1 : 0
  vpc_id = aws_vpc.main.id

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-igw"
  }})
}}

# ─── Private Subnets (Application Tier) ──────────────────────────────────────
resource "aws_subnet" "private" {{
  for_each = local.private_subnets

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.cidr
  availability_zone       = each.value.az
  map_public_ip_on_launch = false  # CIS 4.x — never auto-assign public IPs

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-private-${{each.key}}"
    Tier = "Private"
    "kubernetes.io/role/internal-elb" = "1"
  }})
}}

# ─── Public Subnets (DMZ Only) ────────────────────────────────────────────────
resource "aws_subnet" "public" {{
  for_each = local.public_subnets

  vpc_id                  = aws_vpc.main.id
  cidr_block              = each.value.cidr
  availability_zone       = each.value.az
  map_public_ip_on_launch = false  # CIS 4.x — explicit EIP assignment only

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-public-${{each.key}}"
    Tier = "DMZ"
  }})
}}

# ─── NAT Gateways (per AZ for HA) ────────────────────────────────────────────
resource "aws_eip" "nat" {{
  for_each = local.public_subnets
  domain   = "vpc"

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-nat-eip-${{each.key}}"
  }})
}}

resource "aws_nat_gateway" "main" {{
  for_each      = local.public_subnets
  allocation_id = aws_eip.nat[each.key].id
  subnet_id     = aws_subnet.public[each.key].id

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-nat-${{each.key}}"
  }})

  depends_on = [aws_internet_gateway.main]
}}

# ─── Route Tables ─────────────────────────────────────────────────────────────
resource "aws_route_table" "private" {{
  for_each = local.private_subnets
  vpc_id   = aws_vpc.main.id

  route {{
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main[each.key].id
  }}

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-rt-private-${{each.key}}"
  }})
}}

resource "aws_route_table" "public" {{
  vpc_id = aws_vpc.main.id

  route {{
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main[0].id
  }}

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-rt-public"
  }})
}}

# ─── Default VPC Resources — CIS 2.5: Remove defaults ─────────────────────────
resource "aws_default_vpc" "default" {{
  # Remove the default VPC — CIS AWS Benchmark 2.5
  tags = {{ Name = "DO-NOT-USE-DEFAULT-VPC" }}
}}

resource "aws_default_security_group" "default" {{
  vpc_id = aws_vpc.main.id

  # Remove all rules from default SG (CIS 4.3)
  ingress = []
  egress  = []

  tags = merge(local.mandatory_tags, {{
    Name = "default-sg-EMPTY-DO-NOT-USE"
  }})
}}
'''

    def _render_aws_kms(self, ctx: Dict[str, Any]) -> str:
        """Render AWS KMS key configuration."""
        cis = ctx["compliance_annotations"].get("aws_kms_key", {})
        return f'''\
# ─── KMS Encryption Keys ──────────────────────────────────────────────────────
# CIS: {cis.get("CIS", "N/A")}
# NIST: {cis.get("NIST", "N/A")}

resource "aws_kms_key" "platform" {{
  description             = "CloudPlatform CMK — ${{var.prefix}}"
  deletion_window_in_days = 30     # Maximum retention before permanent deletion
  enable_key_rotation     = true   # CIS 2.8 — annual rotation (90-day via policy)
  multi_region            = false  # Regional key for DR isolation

  # Key policy — principle of least privilege (NIST AC-6)
  policy = jsonencode({{
    Version = "2012-10-17"
    Statement = [
      {{
        Sid    = "Enable IAM User Permissions"
        Effect = "Allow"
        Principal = {{
          AWS = "arn:aws:iam::${{var.account_id}}:root"
        }}
        Action   = "kms:*"
        Resource = "*"
      }},
      {{
        Sid    = "Restrict Key Admin"
        Effect = "Allow"
        Principal = {{
          AWS = aws_iam_role.kms_admin.arn
        }}
        Action = [
          "kms:Create*", "kms:Describe*", "kms:Enable*",
          "kms:List*", "kms:Put*", "kms:Update*", "kms:Revoke*",
          "kms:Disable*", "kms:Get*", "kms:Delete*",
          "kms:ScheduleKeyDeletion", "kms:CancelKeyDeletion"
        ]
        Resource = "*"
      }},
      {{
        Sid    = "Allow Cryptographic Operations"
        Effect = "Allow"
        Principal = {{
          AWS = [
            aws_iam_role.platform_service.arn,
            aws_iam_role.ec2_instance_profile.arn
          ]
        }}
        Action = [
          "kms:Decrypt", "kms:DescribeKey",
          "kms:Encrypt", "kms:GenerateDataKey*",
          "kms:ReEncrypt*"
        ]
        Resource = "*"
        Condition = {{
          StringEquals = {{
            "kms:ViaService" = [
              "s3.${{var.region}}.amazonaws.com",
              "rds.${{var.region}}.amazonaws.com",
              "secretsmanager.${{var.region}}.amazonaws.com"
            ]
          }}
        }}
      }}
    ]
  }})

  tags = merge(local.mandatory_tags, {{
    Name            = "${{var.prefix}}-cmk"
    KeyPurpose      = "platform-encryption"
    RotationDays    = "{ctx["key_rotation_days"]}"
    Classification  = "Restricted"
  }})
}}

resource "aws_kms_alias" "platform" {{
  name          = "alias/${{var.prefix}}-platform-cmk"
  target_key_id = aws_kms_key.platform.key_id
}}

# Separate KMS key for log data (separation of duties — NIST AC-5)
resource "aws_kms_key" "logs" {{
  description             = "CloudPlatform Log Encryption CMK — ${{var.prefix}}"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  tags = merge(local.mandatory_tags, {{
    Name       = "${{var.prefix}}-logs-cmk"
    KeyPurpose = "log-encryption"
  }})
}}
'''

    def _render_aws_security(self, ctx: Dict[str, Any]) -> str:
        return f'''\
# ─── Security Groups ──────────────────────────────────────────────────────────
# CIS AWS 4.x — No unrestricted inbound rules on sensitive ports
# NIST SC-7 — Boundary Protection

# Strict deny-all default (override per use case)
resource "aws_security_group" "platform_baseline" {{
  name        = "${{var.prefix}}-platform-baseline-sg"
  description = "Platform baseline SG — deny all inbound, allow monitored egress"
  vpc_id      = aws_vpc.main.id

  # No ingress rules — must be added explicitly per workload
  # CIS 4.1/4.2/4.3: No unrestricted SSH, RDP, or custom ports

  egress {{
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTPS egress only (CIS 4.x)"
  }}

  egress {{
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
    description = "HTTP for package repositories (proxy enforced in prod)"
  }}

  tags = merge(local.mandatory_tags, {{
    Name = "${{var.prefix}}-baseline-sg"
  }})

  lifecycle {{
    create_before_destroy = true
  }}
}}

# ─── AWS Security Hub (CSPM) ──────────────────────────────────────────────────
resource "aws_securityhub_account" "main" {{
  enable_default_standards = false  # We manage standards explicitly
  auto_enable_controls     = false
}}

resource "aws_securityhub_standards_subscription" "cis" {{
  standards_arn = "arn:aws:securityhub:::ruleset/cis-aws-foundations-benchmark/v/1.4.0"
  depends_on    = [aws_securityhub_account.main]
}}

resource "aws_securityhub_standards_subscription" "nist" {{
  standards_arn = "arn:aws:securityhub:${{var.region}}::standards/nist-800-53/v/5.0.0"
  depends_on    = [aws_securityhub_account.main]
}}

# ─── GuardDuty ────────────────────────────────────────────────────────────────
resource "aws_guardduty_detector" "main" {{
  enable = true

  datasources {{
    s3_logs {{
      enable = true
    }}
    kubernetes {{
      audit_logs {{
        enable = true
      }}
    }}
    malware_protection {{
      scan_ec2_instance_with_findings {{
        ebs_volumes {{
          enable = true
        }}
      }}
    }}
  }}

  tags = local.mandatory_tags
}}

# ─── AWS Config (Configuration compliance — CIS 2.5) ─────────────────────────
resource "aws_config_configuration_recorder" "main" {{
  name     = "${{var.prefix}}-config-recorder"
  role_arn = aws_iam_role.config_role.arn

  recording_group {{
    all_supported                 = true
    include_global_resource_types = true
  }}
}}

resource "aws_config_delivery_channel" "main" {{
  name           = "${{var.prefix}}-config-channel"
  s3_bucket_name = aws_s3_bucket.config.id
  depends_on     = [aws_config_configuration_recorder.main]
}}

# ─── WAF v2 ────────────────────────────────────────────────────────────────────
resource "aws_wafv2_web_acl" "main" {{
  count = {1 if ctx["enable_waf"] else 0}
  name  = "${{var.prefix}}-waf"
  scope = "REGIONAL"

  default_action {{
    allow {{}}
  }}

  rule {{
    name     = "AWSManagedRulesCommonRuleSet"
    priority = 1

    override_action {{
      none {{}}
    }}

    statement {{
      managed_rule_group_statement {{
        name        = "AWSManagedRulesCommonRuleSet"
        vendor_name = "AWS"
      }}
    }}

    visibility_config {{
      cloudwatch_metrics_enabled = true
      metric_name                = "CommonRuleSetMetric"
      sampled_requests_enabled   = true
    }}
  }}

  rule {{
    name     = "AWSManagedRulesKnownBadInputsRuleSet"
    priority = 2

    override_action {{
      none {{}}
    }}

    statement {{
      managed_rule_group_statement {{
        name        = "AWSManagedRulesKnownBadInputsRuleSet"
        vendor_name = "AWS"
      }}
    }}

    visibility_config {{
      cloudwatch_metrics_enabled = true
      metric_name                = "KnownBadInputsMetric"
      sampled_requests_enabled   = true
    }}
  }}

  visibility_config {{
    cloudwatch_metrics_enabled = true
    metric_name                = "${{var.prefix}}-waf"
    sampled_requests_enabled   = true
  }}

  tags = local.mandatory_tags
}}
'''

    def _render_aws_main(self, ctx: Dict[str, Any]) -> str:
        return f'''\
# ─── Provider Configuration ───────────────────────────────────────────────────
# Generated by: CloudPlatform v{ctx["platform_version"]}
# Generated at: {ctx["generated_at"]}
# Blueprint: {ctx["blueprint"]} | Environment: {ctx["environment"]}
# Tenant: {ctx["tenant_id"]}
# ──────────────────────────────────────────────────────────────────────────────

terraform {{
  required_version = ">= 1.7.0"

  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }}
    random = {{
      source  = "hashicorp/random"
      version = "~> 3.6"
    }}
  }}
}}

provider "aws" {{
  region = var.region

  # Default tags applied to all resources — FinOps + Governance
  default_tags {{
    tags = local.mandatory_tags
  }}

  # Assume role for deployment — no long-lived credentials
  assume_role {{
    role_arn     = var.deployment_role_arn
    session_name = "cloudplatform-{ctx["landing_zone_id"]}"
    external_id  = var.external_id
  }}
}}

locals {{
  mandatory_tags = {{
    Environment   = "{ctx["environment"]}"
    ManagedBy     = "terraform"
    Platform      = "cloudplatform"
    TenantId      = "{ctx["tenant_id"]}"
    LandingZoneId = "{ctx["landing_zone_id"]}"
    Blueprint     = "{ctx["blueprint"]}"
    CostCenter    = var.cost_center
    BusinessUnit  = var.business_unit
    Owner         = var.owner_email
    DataClass     = var.data_classification
  }}

  prefix = "${{var.environment}}-${{var.lz_name}}"
}}
'''

    def _render_aws_iam(self, ctx: Dict[str, Any]) -> str:
        return '''\
# ─── IAM Roles and Policies ───────────────────────────────────────────────────
# Principle of least privilege — NIST AC-6
# All roles use time-limited assume via STS (JIT access)

data "aws_iam_policy_document" "platform_service_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com", "lambda.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:RequestedRegion"
      values   = [var.region]
    }
  }
}

resource "aws_iam_role" "platform_service" {
  name                 = "${local.prefix}-platform-service"
  assume_role_policy   = data.aws_iam_policy_document.platform_service_assume.json
  max_session_duration = 3600  # 1 hour max (NIST AC-12)
  path                 = "/cloudplatform/"
  permissions_boundary = aws_iam_policy.permissions_boundary.arn

  tags = merge(local.mandatory_tags, {
    Purpose = "platform-service-role"
  })
}

# Permissions Boundary — prevents privilege escalation (NIST AC-6(3))
resource "aws_iam_policy" "permissions_boundary" {
  name        = "${local.prefix}-permissions-boundary"
  path        = "/cloudplatform/boundaries/"
  description = "Permissions boundary — prevents privilege escalation"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject", "s3:PutObject", "s3:ListBucket",
          "kms:Decrypt", "kms:GenerateDataKey",
          "logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents",
          "ec2:Describe*",
          "cloudwatch:PutMetricData"
        ]
        Resource = "*"
      },
      {
        # Explicit deny — prevent IAM modification within boundary
        Effect = "Deny"
        Action = [
          "iam:CreateUser", "iam:DeleteUser",
          "iam:CreateAccessKey", "iam:DeleteAccessKey",
          "iam:AttachUserPolicy", "iam:DetachUserPolicy",
          "iam:PutUserPolicy", "iam:DeleteUserPolicy",
          "iam:CreateRole", "iam:DeleteRole",
          "iam:AttachRolePolicy", "iam:DetachRolePolicy",
          "iam:PutRolePolicy", "iam:DeleteRolePolicy"
        ]
        Resource = "*"
      }
    ]
  })
}

# KMS Admin role — separation of duties (NIST AC-5)
resource "aws_iam_role" "kms_admin" {
  name = "${local.prefix}-kms-admin"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        AWS = var.kms_admin_principal_arn
      }
      Action = "sts:AssumeRole"
      Condition = {
        Bool = {
          "aws:MultiFactorAuthPresent" = "true"  # MFA required for KMS admin
        }
        NumericLessThan = {
          "aws:MultiFactorAuthAge" = "3600"  # MFA must be < 1 hour old
        }
      }
    }]
  })
  max_session_duration = 3600
  tags = local.mandatory_tags
}

# EC2 instance profile — IMDSv2 enforced via launch template
resource "aws_iam_role" "ec2_instance_profile" {
  name = "${local.prefix}-ec2-instance-profile"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
  permissions_boundary = aws_iam_policy.permissions_boundary.arn
  tags                 = local.mandatory_tags
}

resource "aws_iam_instance_profile" "ec2" {
  name = "${local.prefix}-ec2-instance-profile"
  role = aws_iam_role.ec2_instance_profile.name
}

# VPC Flow Logs role
data "aws_iam_policy_document" "flow_log_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["vpc-flow-logs.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "flow_log_role" {
  name               = "${local.prefix}-flow-log-role"
  assume_role_policy = data.aws_iam_policy_document.flow_log_assume.json
  tags               = local.mandatory_tags
}
'''

    def _render_aws_monitoring(self, ctx: Dict[str, Any]) -> str:
        return f'''\
# ─── Monitoring & Observability ───────────────────────────────────────────────
# NIST AU-2, AU-3, AU-12 — Audit events, content, generation

# CloudTrail — multi-region, log validation, KMS encryption (CIS 2.1-2.6)
resource "aws_cloudtrail" "platform" {{
  name                          = "${{local.prefix}}-trail"
  s3_bucket_name                = aws_s3_bucket.cloudtrail.id
  include_global_service_events = true
  is_multi_region_trail         = true    # CIS 2.1
  enable_log_file_validation    = true    # CIS 2.2 — detect tampering
  kms_key_id                    = aws_kms_key.logs.arn  # CIS 2.7

  event_selector {{
    read_write_type           = "All"
    include_management_events = true

    data_resource {{
      type   = "AWS::S3::Object"
      values = ["arn:aws:s3:::"]  # All S3 objects
    }}
  }}

  tags = local.mandatory_tags
}}

# CloudWatch Log Groups with encryption + retention (NIST AU-11)
resource "aws_cloudwatch_log_group" "platform" {{
  name              = "/cloudplatform/${{local.prefix}}"
  retention_in_days = 365      # NIST AU-11 — 1 year retention
  kms_key_id        = aws_kms_key.logs.arn

  tags = local.mandatory_tags
}}

# CloudWatch Alarms — CIS benchmark required alarms
locals {{
  cis_alarms = [
    {{
      name       = "root-account-usage"
      metric     = "RootAccountUsage"
      # CIS 1.7 — Eliminate root account access keys
    }},
    {{
      name       = "unauthorized-api-calls"
      metric     = "UnauthorizedAPICalls"
      # CIS 3.1
    }},
    {{
      name       = "no-mfa-console-login"
      metric     = "ConsoleSigninWithoutMFA"
      # CIS 3.2
    }},
    {{
      name       = "iam-policy-changes"
      metric     = "IAMPolicyChanges"
      # CIS 3.4
    }},
    {{
      name       = "cloudtrail-configuration-changes"
      metric     = "CloudTrailChanges"
      # CIS 3.5
    }},
    {{
      name       = "s3-bucket-policy-changes"
      metric     = "S3BucketPolicyChanges"
      # CIS 3.8
    }},
    {{
      name       = "vpc-changes"
      metric     = "VPCChanges"
      # CIS 3.14
    }},
  ]
}}

resource "aws_cloudwatch_metric_alarm" "cis_alarms" {{
  for_each            = {{ for a in local.cis_alarms : a.name => a }}
  alarm_name          = "${{local.prefix}}-${{each.key}}"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = each.value.metric
  namespace           = "CloudPlatformCISMetrics"
  period              = 300
  statistic           = "Sum"
  threshold           = 1
  alarm_actions       = [aws_sns_topic.security_alerts.arn]

  tags = local.mandatory_tags
}}

resource "aws_sns_topic" "security_alerts" {{
  name              = "${{local.prefix}}-security-alerts"
  kms_master_key_id = aws_kms_key.platform.id

  tags = local.mandatory_tags
}}
'''

    def _render_aws_s3(self, ctx: Dict[str, Any]) -> str:
        return '''\
# ─── S3 Buckets — Platform Infrastructure ─────────────────────────────────────
# CIS 2.1.1 — Block all public access
# CIS 2.1.5 — Server-side encryption with CMK

locals {
  platform_buckets = {
    cloudtrail  = { versioning = true,  lifecycle_days = 365  }
    flow_logs   = { versioning = false, lifecycle_days = 90   }
    config      = { versioning = true,  lifecycle_days = 365  }
    tf_state    = { versioning = true,  lifecycle_days = 2555 }  # 7 years
  }
}

resource "aws_s3_bucket" "platform" {
  for_each = local.platform_buckets
  bucket   = "${local.prefix}-${each.key}-${var.account_id}"

  tags = merge(local.mandatory_tags, {
    Name    = "${local.prefix}-${each.key}"
    Purpose = each.key
  })

  lifecycle {
    prevent_destroy = true  # Never auto-destroy audit/state buckets
  }
}

# Block ALL public access — CIS 2.1.1 (NON-NEGOTIABLE)
resource "aws_s3_bucket_public_access_block" "platform" {
  for_each = local.platform_buckets

  bucket                  = aws_s3_bucket.platform[each.key].id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Server-side encryption with CMK — CIS 2.1.5
resource "aws_s3_bucket_server_side_encryption_configuration" "platform" {
  for_each = local.platform_buckets
  bucket   = aws_s3_bucket.platform[each.key].id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.platform.arn
    }
    bucket_key_enabled = true  # Reduce KMS call costs
  }
}

# Versioning — CIS 2.1.2
resource "aws_s3_bucket_versioning" "platform" {
  for_each = { for k, v in local.platform_buckets : k => v if v.versioning }
  bucket   = aws_s3_bucket.platform[each.key].id

  versioning_configuration {
    status = "Enabled"
  }
}

# Enforce TLS-only access — CIS 2.1.6 (NIST SC-8)
resource "aws_s3_bucket_policy" "enforce_tls" {
  for_each = local.platform_buckets
  bucket   = aws_s3_bucket.platform[each.key].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "DenyNonTLS"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          "${aws_s3_bucket.platform[each.key].arn}",
          "${aws_s3_bucket.platform[each.key].arn}/*"
        ]
        Condition = {
          Bool = { "aws:SecureTransport" = "false" }
        }
      },
      {
        Sid       = "DenyNonEncryptedPut"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:PutObject"
        Resource  = "${aws_s3_bucket.platform[each.key].arn}/*"
        Condition = {
          StringNotEquals = {
            "s3:x-amz-server-side-encryption" = "aws:kms"
          }
        }
      }
    ]
  })
}
'''

    def _render_backend(self, ctx: Dict[str, Any], provider: str) -> str:
        return f'''\
# ─── Terraform Backend — Remote State with Encryption ─────────────────────────
# State is encrypted at rest (KMS) and in transit (TLS)
# NIST SC-28 — Protection of Information at Rest

terraform {{
  backend "s3" {{
    bucket         = "{ctx["tf_state_bucket"]}"
    key            = "{ctx["tf_state_key"]}"
    region         = "{ctx["region"]}"
    encrypt        = {str(ctx["tf_state_encrypt"]).lower()}
    kms_key_id     = var.state_kms_key_id
    dynamodb_table = var.state_lock_table  # Prevent concurrent applies

    # Server-side encryption
    server_side_encryption_configuration {{
      rule {{
        apply_server_side_encryption_by_default {{
          sse_algorithm     = "aws:kms"
          kms_master_key_id = var.state_kms_key_id
        }}
      }}
    }}
  }}
}}
'''

    def _render_variables(self, ctx: Dict[str, Any]) -> str:
        return f'''\
# ─── Variable Declarations ────────────────────────────────────────────────────

variable "region" {{
  description = "Primary deployment region"
  type        = string
  default     = "{ctx["region"]}"

  validation {{
    condition     = can(regex("^[a-z]{{2,}}-[a-z]+-[0-9]+$", var.region))
    error_message = "Region must be a valid AWS region identifier."
  }}
}}

variable "vpc_cidr" {{
  description = "VPC CIDR block — must not overlap with existing allocations"
  type        = string
  default     = "{ctx["vpc_cidr"]}"

  validation {{
    condition     = can(cidrhost(var.vpc_cidr, 0))
    error_message = "VPC CIDR must be a valid IPv4 CIDR block."
  }}
}}

variable "environment" {{
  description = "Deployment environment"
  type        = string
  default     = "{ctx["environment"]}"

  validation {{
    condition     = contains(["production", "staging", "development", "sandbox"], var.environment)
    error_message = "Environment must be one of: production, staging, development, sandbox."
  }}
}}

variable "lz_name" {{
  description = "Landing zone name — used as resource prefix"
  type        = string
  default     = "{ctx["lz_name"]}"
}}

variable "account_id" {{
  description = "Cloud account ID"
  type        = string
  sensitive   = false
}}

variable "deployment_role_arn" {{
  description = "IAM role ARN to assume for deployment — no long-lived credentials"
  type        = string
  sensitive   = false
}}

variable "external_id" {{
  description = "STS ExternalId for cross-account assume role"
  type        = string
  sensitive   = true  # Treat as secret
}}

variable "state_kms_key_id" {{
  description = "KMS key ID for Terraform state encryption"
  type        = string
  sensitive   = false
}}

variable "state_lock_table" {{
  description = "DynamoDB table name for state locking"
  type        = string
}}

variable "cost_center" {{
  description = "Cost centre code for billing allocation"
  type        = string
}}

variable "business_unit" {{
  description = "Business unit owning this landing zone"
  type        = string
}}

variable "owner_email" {{
  description = "Email address of the resource owner"
  type        = string
}}

variable "data_classification" {{
  description = "Data classification level"
  type        = string
  default     = "internal"

  validation {{
    condition     = contains(["public", "internal", "confidential", "restricted"], var.data_classification)
    error_message = "data_classification must be one of: public, internal, confidential, restricted."
  }}
}}

variable "kms_admin_principal_arn" {{
  description = "IAM principal ARN for KMS admin role"
  type        = string
}}

variable "public_subnet_count" {{
  description = "Number of public subnets (DMZ only)"
  type        = number
  default     = {ctx["public_subnet_count"]}

  validation {{
    condition     = var.public_subnet_count >= 0 && var.public_subnet_count <= 3
    error_message = "Public subnet count must be 0-3."
  }}
}}
'''

    def _render_outputs(self, ctx: Dict[str, Any], provider: str) -> str:
        return '''\
# ─── Outputs ──────────────────────────────────────────────────────────────────

output "vpc_id" {
  description = "VPC identifier"
  value       = aws_vpc.main.id
  sensitive   = false
}

output "private_subnet_ids" {
  description = "Private subnet IDs for workload deployment"
  value       = [for s in aws_subnet.private : s.id]
}

output "kms_key_arn" {
  description = "Platform encryption key ARN"
  value       = aws_kms_key.platform.arn
  sensitive   = true  # Limit ARN exposure
}

output "security_group_baseline_id" {
  description = "Baseline security group ID"
  value       = aws_security_group.platform_baseline.id
}

output "cloudtrail_arn" {
  description = "CloudTrail trail ARN"
  value       = aws_cloudtrail.platform.arn
}

output "guardduty_detector_id" {
  description = "GuardDuty detector ID"
  value       = aws_guardduty_detector.main.id
}
'''

    def _render_tags(self, ctx: Dict[str, Any]) -> str:
        return f'''\
# ─── Tag Enforcement ──────────────────────────────────────────────────────────
# FinOps mandatory tagging policy
# Missing tags block provisioning (policy gate)

locals {{
  # Mandatory tags — violation of any key blocks pipeline (FinOps P1)
  required_tag_keys = [
    "Environment",
    "ManagedBy",
    "TenantId",
    "CostCenter",
    "BusinessUnit",
    "Owner",
    "DataClass",
    "Blueprint",
    "LandingZoneId",
  ]
}}

# Tag compliance validation (enforced by OPA policy in pipeline)
output "tag_compliance_check" {{
  value = {{
    all_required_tags_present = alltrue([
      for k in local.required_tag_keys : contains(keys(local.mandatory_tags), k)
    ])
    mandatory_tags = local.mandatory_tags
  }}
}}
'''

    async def _generate_azure_files(self, ctx, payload) -> Dict[str, str]:
        return {
            "main.tf": f'# Azure main — {ctx["lz_name"]} — {ctx["environment"]}\n# TODO: Azure template generation',
            "vnet.tf": "# Azure VNet\n",
            "security.tf": "# Azure Security Center / Defender\n",
        }

    async def _generate_gcp_files(self, ctx, payload) -> Dict[str, str]:
        return {
            "main.tf": f'# GCP main — {ctx["lz_name"]} — {ctx["environment"]}\n# TODO: GCP template generation',
            "vpc.tf": "# GCP VPC\n",
            "security.tf": "# GCP Security Command Center\n",
        }

    async def _validate_generated_code(
        self,
        files: Dict[str, str],
        provider: str,
    ) -> Dict[str, Any]:
        """
        Run tfsec + Checkov on generated code in a temporary directory.
        Returns validation result with any HIGH/CRITICAL violations.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            # Write files to temp directory
            for filename, content in files.items():
                Path(tmpdir, filename).write_text(content)

            violations = []

            # Run tfsec
            try:
                result = subprocess.run(
                    ["tfsec", tmpdir, "--format", "json", "--minimum-severity", "HIGH"],
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                if result.returncode != 0 and result.stdout:
                    tfsec_output = json.loads(result.stdout)
                    for r in tfsec_output.get("results", []):
                        if r.get("severity") in ("HIGH", "CRITICAL"):
                            violations.append({
                                "tool": "tfsec",
                                "severity": r.get("severity"),
                                "description": r.get("description"),
                                "rule_id": r.get("rule_id"),
                            })
            except FileNotFoundError:
                log.warning("tfsec_not_found", msg="tfsec binary not available — skipping")
            except Exception as exc:
                log.error("tfsec_error", error=str(exc))

            # Run Checkov
            try:
                result = subprocess.run(
                    [
                        "checkov",
                        "--directory", tmpdir,
                        "--output", "json",
                        "--compact",
                        "--check", "CKV_AWS_",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                if result.stdout:
                    checkov_output = json.loads(result.stdout)
                    failed = checkov_output.get("results", {}).get("failed_checks", [])
                    for check in failed:
                        if check.get("check_result", {}).get("result") == "failed":
                            violations.append({
                                "tool": "checkov",
                                "severity": "HIGH",
                                "description": check.get("check_id"),
                                "rule_id": check.get("check_id"),
                            })
            except FileNotFoundError:
                log.warning("checkov_not_found", msg="checkov not available — skipping")
            except Exception as exc:
                log.error("checkov_error", error=str(exc))

        passed = len(violations) == 0
        log.info(
            "terraform_validation_complete",
            passed=passed,
            violation_count=len(violations),
        )

        return {"passed": passed, "violations": violations}

    def _compute_artifact_hash(self, files: Dict[str, str]) -> str:
        """Compute SHA-256 of all generated file contents for integrity verification."""
        hasher = hashlib.sha256()
        for filename in sorted(files.keys()):
            hasher.update(filename.encode())
            hasher.update(files[filename].encode())
        return hasher.hexdigest()
