package autocloud.provisioning

import future.keywords.in

default allow = false

approved_types := {
    "aws_vpc", "aws_ec2_instance", "aws_s3_bucket",
    "azurerm_virtual_network", "azurerm_subnet",
}

allow {
    input.resource_type in approved_types
    count(violations) == 0
}

violations[msg] {
    input.environment == "production"
    privileged := {"platform_admin", "cloud_admin", "infra_lead"}
    not any_role_in_set(input.user_roles, privileged)
    msg := "Production provisioning requires platform_admin or cloud_admin role"
}

any_role_in_set(roles, target_set) {
    some role in roles
    role in target_set
}

required_approvals := ["cloud_admin"] { input.environment == "production" }
required_approvals := [] { input.environment != "production" }
