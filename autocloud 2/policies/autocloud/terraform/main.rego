package autocloud.terraform

import future.keywords.in

default allow = false

allow {
    count(violations) == 0
}

violations[msg] {
    input.environment == "production"
    not input.terraform_files
    msg := "Production deployments require Terraform files"
}

violations[msg] {
    input.environment == "production"
    not input.change_record_id
    msg := "Production deployments require a ServiceNow change record"
}

warnings[msg] {
    input.environment != "production"
    msg := "Non-production: some compliance controls relaxed"
}
