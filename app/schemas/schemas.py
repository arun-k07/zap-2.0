"""
Pydantic v2 Schemas — Request/Response Validation

All schemas enforce strict input validation to prevent injection attacks.
Sensitive fields are excluded from response serialization.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class PlatformBaseModel(BaseModel):
    """Base model with shared config."""
    model_config = {"from_attributes": True, "str_strip_whitespace": True}


# ─── Auth Schemas ─────────────────────────────────────────────────────────────

class LoginRequest(PlatformBaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    mfa_code: Optional[str] = Field(None, min_length=6, max_length=8)

    @field_validator("email")
    @classmethod
    def normalise_email(cls, v: str) -> str:
        return v.lower().strip()


class TokenResponse(PlatformBaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    mfa_required: bool = False


class RefreshRequest(PlatformBaseModel):
    refresh_token: str


class MFASetupResponse(PlatformBaseModel):
    secret: str
    qr_uri: str
    backup_codes: List[str]


class MFAVerifyRequest(PlatformBaseModel):
    code: str = Field(min_length=6, max_length=8)


# ─── User Schemas ─────────────────────────────────────────────────────────────

class UserCreate(PlatformBaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)
    roles: List[str] = Field(default_factory=list)

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 12:
            raise ValueError("Password must be at least 12 characters (NIST SP 800-63B)")
        return v


class UserResponse(PlatformBaseModel):
    id: UUID
    email: str
    full_name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    status: str
    mfa_enabled: bool
    last_login_at: Optional[datetime]
    created_at: datetime
    roles: Optional[list] = None


class UserUpdate(PlatformBaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=255)
    status: Optional[str] = None


# ─── Cloud Account Schemas ────────────────────────────────────────────────────

class CloudAccountCreate(PlatformBaseModel):
    provider: str = Field(pattern=r"^(aws|azure|gcp)$")
    account_id: str = Field(min_length=1, max_length=255)
    account_name: str = Field(min_length=1, max_length=255)
    region: Optional[str] = None
    credentials: Dict[str, str]  # Immediately forwarded to Vault, never stored


class CloudAccountResponse(PlatformBaseModel):
    id: UUID
    provider: str
    account_id: str
    account_name: str
    region: Optional[str]
    status: str
    last_discovery_at: Optional[datetime]
    created_at: datetime
    # credentials deliberately excluded


# ─── Landing Zone Schemas ─────────────────────────────────────────────────────

class IdentityConfig(PlatformBaseModel):
    idp_provider: str = Field(default="azure_ad")
    sso_protocol: str = Field(default="saml2")
    mfa_enforcement: bool = True
    jit_access_enabled: bool = True
    session_timeout_hours: int = Field(default=8, ge=1, le=24)


class NetworkConfig(PlatformBaseModel):
    cidr_block: str = Field(pattern=r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$")
    availability_zones: int = Field(default=3, ge=2, le=6)
    private_subnet_count: int = Field(default=3, ge=1, le=10)
    public_subnet_count: int = Field(default=1, ge=0, le=3)
    enable_flow_logs: bool = True
    egress_mode: str = Field(default="nat_gateway")  # nat_gateway | proxy | direct


class SecurityConfig(PlatformBaseModel):
    encryption_at_rest: bool = True
    encryption_in_transit: bool = True
    key_rotation_days: int = Field(default=90, ge=30, le=365)
    tls_minimum_version: str = Field(default="TLS1_2")
    enable_cspm: bool = True
    enable_vulnerability_scanning: bool = True
    enable_waf: bool = True
    enable_ddos_protection: bool = True
    compliance_frameworks: List[str] = Field(
        default_factory=lambda: ["CIS_AWS_1.5", "NIST_800_53", "SOC2"]
    )


class LandingZoneCreate(PlatformBaseModel):
    name: str = Field(min_length=3, max_length=255, pattern=r"^[a-z0-9\-]+$")
    cloud_account_id: UUID
    environment: str = Field(pattern=r"^(production|staging|development|sandbox)$")
    blueprint_id: str
    region: str
    identity_config: IdentityConfig = Field(default_factory=IdentityConfig)
    network_config: NetworkConfig
    security_config: SecurityConfig = Field(default_factory=SecurityConfig)
    tags: Dict[str, str] = Field(default_factory=dict)
    change_record_id: Optional[str] = None  # ServiceNow CHG-xxxxxx — required for PROD

    @model_validator(mode="after")
    def require_change_record_for_prod(self) -> "LandingZoneCreate":
        if self.environment == "production" and not self.change_record_id:
            raise ValueError("change_record_id is required for production landing zones")
        return self

    @field_validator("tags")
    @classmethod
    def validate_mandatory_tags(cls, v: Dict[str, str]) -> Dict[str, str]:
        mandatory = {"Environment", "Owner", "CostCenter", "BusinessUnit"}
        missing = mandatory - set(v.keys())
        if missing:
            raise ValueError(f"Missing mandatory tags: {missing}")
        return v


class LandingZoneResponse(PlatformBaseModel):
    id: UUID
    name: str
    environment: str
    blueprint_id: str
    blueprint_version: str
    status: str
    region: str
    cidr_block: Optional[str]
    compliance_score: Optional[int]
    drift_detected: bool
    last_applied_at: Optional[datetime]
    created_at: datetime
    tags: Dict[str, str]


class LandingZoneDetail(LandingZoneResponse):
    configuration: Dict[str, Any]
    last_drift_check_at: Optional[datetime]
    compliance_frameworks: List[str]


# ─── Pipeline Schemas ─────────────────────────────────────────────────────────

class PipelineTrigger(PlatformBaseModel):
    landing_zone_id: UUID
    blueprint_version: Optional[str] = None
    scm_branch: Optional[str] = Field(None, max_length=255)
    scm_commit: Optional[str] = Field(None, min_length=7, max_length=40)
    change_record_id: Optional[str] = None
    override_approval: bool = False


class PipelineApprove(PlatformBaseModel):
    comment: Optional[str] = Field(None, max_length=2000)


class PipelineResponse(PlatformBaseModel):
    id: UUID
    pipeline_number: int
    name: str
    status: str
    landing_zone_id: Optional[UUID]
    triggered_by: Optional[UUID]
    trigger_type: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[int]
    secrets_scan_result: Optional[str]
    sast_result: Optional[str]
    policy_gate_result: Optional[str]
    terraform_plan_result: Optional[str]
    cost_estimate_delta: Optional[int]
    approval_required: bool
    approved_by: Optional[UUID]
    stages: List[Dict[str, Any]]
    created_at: datetime


# ─── Compliance Schemas ───────────────────────────────────────────────────────

class FindingSuppressRequest(PlatformBaseModel):
    reason: str = Field(min_length=20, max_length=2000)
    exception_expires_days: Optional[int] = Field(None, ge=1, le=365)


class ComplianceFindingResponse(PlatformBaseModel):
    id: UUID
    finding_id: str
    title: str
    severity: str
    status: str
    framework: Optional[str]
    control_id: Optional[str]
    remediation_guidance: Optional[str]
    detected_by: Optional[str]
    first_detected_at: datetime
    last_detected_at: datetime
    resource_id: Optional[UUID]
    landing_zone_id: Optional[UUID]


class ComplianceScoreResponse(PlatformBaseModel):
    overall_score: int
    framework_scores: Dict[str, int]
    total_findings: int
    findings_by_severity: Dict[str, int]
    last_assessed_at: datetime


# ─── Golden Image Schemas ─────────────────────────────────────────────────────

class GoldenImageCreate(PlatformBaseModel):
    name: str = Field(min_length=3, max_length=255, pattern=r"^[a-z0-9\-\.]+$")
    version: str = Field(pattern=r"^\d+\.\d+(\.\d+)?$")
    os_family: str = Field(pattern=r"^(ubuntu|rhel|windows|amazon_linux)$")
    os_version: str
    cis_benchmark_version: Optional[str] = None
    target_clouds: List[str] = Field(min_length=1)
    extra_ansible_vars: Optional[Dict[str, Any]] = None


class GoldenImageApprove(PlatformBaseModel):
    comment: Optional[str] = Field(None, max_length=2000)


class GoldenImageResponse(PlatformBaseModel):
    id: UUID
    name: str
    version: str
    os_family: str
    os_version: str
    status: str
    cis_score: Optional[int]
    critical_cve_count: Optional[int]
    high_cve_count: Optional[int]
    aws_ami_id: Optional[str]
    azure_image_id: Optional[str]
    gcp_image_name: Optional[str]
    approved_by: Optional[UUID]
    approved_at: Optional[datetime]
    created_at: datetime


# ─── Change Record Schemas ────────────────────────────────────────────────────

class ChangeRecordCreate(PlatformBaseModel):
    title: str = Field(min_length=5, max_length=500)
    description: Optional[str] = Field(None, max_length=5000)
    change_type: str = Field(default="standard", pattern=r"^(standard|normal|emergency)$")
    risk_level: str = Field(default="medium", pattern=r"^(low|medium|high|critical)$")
    landing_zone_id: Optional[UUID] = None
    planned_start_at: Optional[datetime] = None
    planned_end_at: Optional[datetime] = None


class ChangeApprovalRequest(PlatformBaseModel):
    decision: str = Field(pattern=r"^(approved|rejected)$")
    comment: Optional[str] = Field(None, max_length=2000)


class ChangeRecordResponse(PlatformBaseModel):
    id: UUID
    servicenow_id: Optional[str]
    title: str
    change_type: str
    risk_level: str
    status: str
    requested_by: UUID
    planned_start_at: Optional[datetime]
    planned_end_at: Optional[datetime]
    created_at: datetime


# ─── IPAM Schemas ─────────────────────────────────────────────────────────────

class CIDRReservationRequest(PlatformBaseModel):
    cidr: str = Field(pattern=r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}/\d{1,2}$")
    network_name: str = Field(min_length=3, max_length=255)
    provider: str = Field(pattern=r"^(aws|azure|gcp)$")
    region: str
    environment: str = Field(pattern=r"^(production|staging|development|sandbox)$")
    landing_zone_id: Optional[UUID] = None


class CIDRConflictCheck(PlatformBaseModel):
    cidr: str
    provider: str
    region: str


class CIDRConflictResponse(PlatformBaseModel):
    cidr: str
    has_conflict: bool
    conflicts: List[Dict[str, Any]]


# ─── Audit Schemas ────────────────────────────────────────────────────────────

class AuditEventResponse(PlatformBaseModel):
    id: int
    event_uuid: UUID
    occurred_at: datetime
    event_type: str
    action: str
    outcome: str
    actor: str
    actor_ip: Optional[str]
    resource_type: Optional[str]
    resource_id: Optional[str]
    risk_level: Optional[str]


class AuditQueryParams(PlatformBaseModel):
    event_type: Optional[str] = None
    actor: Optional[str] = None
    outcome: Optional[str] = None
    from_date: Optional[datetime] = None
    to_date: Optional[datetime] = None
    resource_type: Optional[str] = None
    limit: int = Field(default=50, ge=1, le=500)
    offset: int = Field(default=0, ge=0)


# ─── FinOps Schemas ───────────────────────────────────────────────────────────

class BudgetAlertCreate(PlatformBaseModel):
    name: str = Field(min_length=3, max_length=255)
    cloud_account_id: UUID
    threshold_usd: int = Field(ge=1)
    alert_at_percentages: List[int] = Field(default=[80, 90, 100])
    notification_emails: List[EmailStr]


class CostSummaryResponse(PlatformBaseModel):
    period: str
    total_cost_usd: float
    by_provider: Dict[str, float]
    by_service: Dict[str, float]
    by_environment: Dict[str, float]
    untagged_resource_cost_usd: float
    forecast_eom_usd: float


# ─── Pagination ───────────────────────────────────────────────────────────────

class PaginatedResponse(PlatformBaseModel):
    items: List[Any]
    total: int
    limit: int
    offset: int
    has_more: bool
