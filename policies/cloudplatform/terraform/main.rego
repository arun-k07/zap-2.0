# policies/cloudplatform/terraform/main.rego
package cloudplatform.terraform

import future.keywords.if
import future.keywords.in

# Default deny — fail closed
default allow := false

# Allow if no violations
allow if {
    count(violations) == 0
}

# ─── Policy Violations ───────────────────────────────────────────────────────

violations[msg] if {
    input.environment == "production"
    not input.compliance_frameworks
    msg := "Production landing zones must specify compliance frameworks"
}

violations[msg] if {
    input.environment == "production"
    not "CIS_AWS_1.5" in input.compliance_frameworks
    not "CIS_AZURE_1.5" in input.compliance_frameworks
    not "CIS_GCP_1.3" in input.compliance_frameworks
    msg := "Production landing zones must align with at least one CIS benchmark"
}

# Prevent unrestricted internet access in production
violations[msg] if {
    input.environment == "production"
    resource := input.resources[_]
    resource.type == "aws_security_group_rule"
    resource.config.cidr_blocks[_] == "0.0.0.0/0"
    resource.config.from_port == 22
    msg := sprintf("SSH open to the internet detected in resource %s [CIS 4.1]", [resource.name])
}

violations[msg] if {
    input.environment == "production"
    resource := input.resources[_]
    resource.type == "aws_security_group_rule"
    resource.config.cidr_blocks[_] == "0.0.0.0/0"
    resource.config.from_port == 3389
    msg := sprintf("RDP open to the internet detected in resource %s [CIS 4.2]", [resource.name])
}

# Enforce KMS encryption on all S3 buckets
violations[msg] if {
    resource := input.resources[_]
    resource.type == "aws_s3_bucket"
    not _has_kms_encryption(resource)
    msg := sprintf("S3 bucket %s missing KMS encryption [CIS 2.1.5]", [resource.name])
}

# Enforce flow logs on all VPCs
violations[msg] if {
    resource := input.resources[_]
    resource.type == "aws_vpc"
    not _has_flow_logs(resource, input.resources)
    msg := sprintf("VPC %s missing flow logs [CIS 3.9]", [resource.name])
}

# Mandatory tags
required_tags := {"Environment", "Owner", "CostCenter", "BusinessUnit", "ManagedBy"}

violations[msg] if {
    resource := input.resources[_]
    resource.type != "aws_s3_bucket_policy"
    missing_tags := required_tags - {k | resource.config.tags[k]}
    count(missing_tags) > 0
    msg := sprintf("Resource %s missing mandatory tags: %v [FinOps P1]", [resource.name, missing_tags])
}

# ─── Helper Rules ─────────────────────────────────────────────────────────────

_has_kms_encryption(resource) if {
    resource.config.server_side_encryption_configuration[_].rule[_].apply_server_side_encryption_by_default.sse_algorithm == "aws:kms"
}

_has_flow_logs(vpc_resource, all_resources) if {
    resource := all_resources[_]
    resource.type == "aws_flow_log"
    resource.config.vpc_id == vpc_resource.name
}

# ─── Warnings (non-blocking) ─────────────────────────────────────────────────

warnings[msg] if {
    input.environment != "production"
    input.environment != "staging"
    msg := "Non-production environments have relaxed controls — do not use for sensitive workloads"
}
