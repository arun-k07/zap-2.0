package autocloud.ipam

import future.keywords.in

default allow = false

allow {
    count(conflicts) == 0
    valid_prefix_length
}

conflicts[cidr] {
    cidr := input.existing_allocations[_]
    cidr == input.requested_cidr
}

valid_prefix_length {
    parts := split(input.requested_cidr, "/")
    to_number(parts[1]) <= 28
}

warnings[msg] {
    parts := split(input.requested_cidr, "/")
    to_number(parts[1]) < 16
    msg := "Supernet allocation larger than /16 — verify intent"
}
