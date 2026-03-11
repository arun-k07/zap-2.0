"""
SQLAlchemy ORM Models — PostgreSQL

All tables use:
- UUID primary keys (non-enumerable, NIST IA-3)
- created_at / updated_at timestamps
- soft_deleted_at for audit trail preservation
- tenant_id for multi-tenancy isolation
- Row-level security (RLS) enforced via PostgreSQL policies
"""

import uuid
from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base


def gen_uuid() -> uuid.UUID:
    return uuid.uuid4()


class TimestampMixin:
    """Automatic audit timestamps on all tables."""
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    deleted_at = Column(DateTime(timezone=True), nullable=True)  # Soft delete


class TenantMixin:
    """Multi-tenancy isolation column."""
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)


# ─── Tenant / Organization ────────────────────────────────────────────────────

class Tenant(Base, TimestampMixin):
    __tablename__ = "tenants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False, unique=True)
    slug = Column(String(100), nullable=False, unique=True)
    plan = Column(String(50), nullable=False, default="enterprise")
    status = Column(String(20), nullable=False, default="active")
    # Compliance frameworks this tenant must adhere to
    compliance_frameworks = Column(ARRAY(String), nullable=False, default=["CIS", "NIST_800_53"])
    metadata_ = Column("metadata", JSONB, nullable=False, default=dict)

    users = relationship("User", back_populates="tenant")
    landing_zones = relationship("LandingZone", back_populates="tenant")
    cloud_accounts = relationship("CloudAccount", back_populates="tenant")

    __table_args__ = (
        Index("ix_tenants_slug", "slug"),
    )


# ─── Users & Identity ─────────────────────────────────────────────────────────

class UserStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    LOCKED = "locked"          # Failed login lockout (CIS 4.2)
    PENDING_MFA = "pending_mfa"


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    email = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    status = Column(Enum(UserStatus), nullable=False, default=UserStatus.PENDING_MFA)

    # MFA (NIST IA-2, CIS 1.10)
    mfa_enabled = Column(Boolean, nullable=False, default=False)
    mfa_secret = Column(Text, nullable=True)  # Encrypted TOTP secret
    mfa_backup_codes = Column(JSONB, nullable=True)  # Encrypted backup codes

    # Login security
    failed_login_count = Column(Integer, nullable=False, default=0)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    last_login_ip = Column(String(45), nullable=True)  # IPv6 compatible
    password_changed_at = Column(DateTime(timezone=True), nullable=True)

    # External IdP (SSO)
    external_id = Column(String(255), nullable=True)   # IdP subject ID
    idp_provider = Column(String(50), nullable=True)   # azure_ad | okta | ping

    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan",
                         foreign_keys="UserRole.user_id")
    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="user")
    tenant = relationship("Tenant", back_populates="users")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
        Index("ix_users_tenant_email", "tenant_id", "email"),
        Index("ix_users_external_id", "external_id"),
    )


class UserSession(Base, TimestampMixin):
    """Active session tracking for forced invalidation (NIST AC-12)."""
    __tablename__ = "user_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    jti = Column(String(255), nullable=False, unique=True)  # JWT ID
    refresh_jti = Column(String(255), nullable=True, unique=True)
    client_ip = Column(String(45), nullable=True)
    user_agent = Column(Text, nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="sessions")


class Role(Base, TimestampMixin):
    """Platform-defined RBAC roles."""
    __tablename__ = "roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    permissions = Column(JSONB, nullable=False, default=list)  # ["lz:create", "policy:read"]
    is_system_role = Column(Boolean, nullable=False, default=False)

    user_roles = relationship("UserRole", back_populates="role")

    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_roles_tenant_name"),
    )


class UserRole(Base, TimestampMixin):
    """User ↔ Role many-to-many with optional scope restriction."""
    __tablename__ = "user_roles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id"), nullable=False)
    # Optional scope: restrict role to specific landing zone / environment
    scope_type = Column(String(50), nullable=True)   # "landing_zone" | "environment"
    scope_id = Column(UUID(as_uuid=True), nullable=True)
    granted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=True)  # JIT access

    user = relationship("User", foreign_keys=[user_id], back_populates="roles")
    role = relationship("Role", back_populates="user_roles")


class APIKey(Base, TimestampMixin):
    """Service account API keys — stored as SHA-256 hash only."""
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    tenant_id = Column(UUID(as_uuid=True), nullable=False)
    name = Column(String(100), nullable=False)
    key_hash = Column(String(64), nullable=False, unique=True)
    key_prefix = Column(String(8), nullable=False)   # First 8 chars for identification
    scopes = Column(JSONB, nullable=False, default=list)
    expires_at = Column(DateTime(timezone=True), nullable=True)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="api_keys")


# ─── Cloud Accounts ───────────────────────────────────────────────────────────

class CloudProvider(str, PyEnum):
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class CloudAccount(Base, TimestampMixin):
    """Registered cloud provider account/subscription/project."""
    __tablename__ = "cloud_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    provider = Column(Enum(CloudProvider), nullable=False)
    account_id = Column(String(255), nullable=False)   # AWS account ID / Azure subscription / GCP project
    account_name = Column(String(255), nullable=False)
    region = Column(String(100), nullable=True)
    # Credentials stored as Vault reference path — never plaintext
    vault_credential_path = Column(String(500), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    last_discovery_at = Column(DateTime(timezone=True), nullable=True)
    compliance_status = Column(JSONB, nullable=True)

    tenant = relationship("Tenant", back_populates="cloud_accounts")
    landing_zones = relationship("LandingZone", back_populates="cloud_account")

    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", "account_id", name="uq_cloud_accounts"),
        Index("ix_cloud_accounts_tenant", "tenant_id", "provider"),
    )


# ─── Landing Zones ────────────────────────────────────────────────────────────

class LandingZoneStatus(str, PyEnum):
    DRAFT = "draft"
    PLANNING = "planning"
    PROVISIONING = "provisioning"
    ACTIVE = "active"
    DRIFTED = "drifted"
    FAILED = "failed"
    DECOMMISSIONING = "decommissioning"
    DECOMMISSIONED = "decommissioned"


class EnvironmentType(str, PyEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"
    SANDBOX = "sandbox"


class LandingZone(Base, TimestampMixin):
    """Provisioned multi-cloud landing zone with full configuration state."""
    __tablename__ = "landing_zones"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    cloud_account_id = Column(UUID(as_uuid=True), ForeignKey("cloud_accounts.id"), nullable=False)
    name = Column(String(255), nullable=False)
    environment = Column(Enum(EnvironmentType), nullable=False)
    blueprint_id = Column(String(100), nullable=False)   # "hub-spoke-v2", "zero-trust-v1"
    blueprint_version = Column(String(50), nullable=False)
    status = Column(Enum(LandingZoneStatus), nullable=False, default=LandingZoneStatus.DRAFT)

    # Network configuration
    cidr_block = Column(String(20), nullable=True)
    region = Column(String(100), nullable=False)

    # Compliance & governance
    compliance_frameworks = Column(ARRAY(String), nullable=False, default=list)
    compliance_score = Column(Integer, nullable=True)    # 0-100

    # Terraform state reference
    terraform_state_key = Column(String(500), nullable=True)
    terraform_workspace = Column(String(100), nullable=True)
    last_applied_at = Column(DateTime(timezone=True), nullable=True)
    last_drift_check_at = Column(DateTime(timezone=True), nullable=True)
    drift_detected = Column(Boolean, nullable=False, default=False)

    # Configuration blob (encrypted at rest)
    configuration = Column(JSONB, nullable=False, default=dict)
    tags = Column(JSONB, nullable=False, default=dict)

    # Relationships
    tenant = relationship("Tenant", back_populates="landing_zones")
    cloud_account = relationship("CloudAccount", back_populates="landing_zones")
    resources = relationship("CloudResource", back_populates="landing_zone")
    pipelines = relationship("Pipeline", back_populates="landing_zone")
    compliance_findings = relationship("ComplianceFinding", back_populates="landing_zone")
    change_records = relationship("ChangeRecord", back_populates="landing_zone")

    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_landing_zones_tenant_name"),
        Index("ix_landing_zones_tenant_status", "tenant_id", "status"),
    )


# ─── Cloud Resources (CMDB) ───────────────────────────────────────────────────

class CloudResource(Base, TimestampMixin):
    """Discovered or provisioned cloud resource — serves as CMDB record."""
    __tablename__ = "cloud_resources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    landing_zone_id = Column(UUID(as_uuid=True), ForeignKey("landing_zones.id"), nullable=True)
    cloud_account_id = Column(UUID(as_uuid=True), ForeignKey("cloud_accounts.id"), nullable=False)

    # Resource identity
    resource_id = Column(String(500), nullable=False)       # Cloud native ID
    resource_type = Column(String(100), nullable=False)     # aws_vpc, azurerm_vnet
    resource_name = Column(String(255), nullable=True)
    provider = Column(Enum(CloudProvider), nullable=False)
    region = Column(String(100), nullable=False)
    arn_or_id = Column(String(500), nullable=True)

    # Governance
    is_managed = Column(Boolean, nullable=False, default=True)  # Terraform managed?
    drift_status = Column(String(20), nullable=False, default="clean")  # clean | drifted | unknown
    last_drift_check_at = Column(DateTime(timezone=True), nullable=True)
    tags = Column(JSONB, nullable=False, default=dict)
    tag_compliance_score = Column(Integer, nullable=True)   # % of mandatory tags present

    # Configuration snapshot
    configuration = Column(JSONB, nullable=False, default=dict)
    configuration_hash = Column(String(64), nullable=True)   # SHA-256 for drift detection

    # Classification (ISO 27001 A.8)
    data_classification = Column(String(50), nullable=True)  # public | internal | confidential | restricted
    owner = Column(String(255), nullable=True)
    cost_center = Column(String(100), nullable=True)

    landing_zone = relationship("LandingZone", back_populates="resources")

    __table_args__ = (
        UniqueConstraint("tenant_id", "provider", "resource_id", name="uq_cloud_resources"),
        Index("ix_cloud_resources_tenant_type", "tenant_id", "resource_type"),
        Index("ix_cloud_resources_drift", "tenant_id", "drift_status"),
    )


# ─── Pipelines ────────────────────────────────────────────────────────────────

class PipelineStatus(str, PyEnum):
    PENDING = "pending"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    APPLYING = "applying"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Pipeline(Base, TimestampMixin):
    """CI/CD pipeline execution record."""
    __tablename__ = "pipelines"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    landing_zone_id = Column(UUID(as_uuid=True), ForeignKey("landing_zones.id"), nullable=True)
    name = Column(String(255), nullable=False)
    pipeline_number = Column(BigInteger, nullable=False)  # Sequential for display
    status = Column(Enum(PipelineStatus), nullable=False, default=PipelineStatus.PENDING)

    # Trigger
    triggered_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    trigger_type = Column(String(50), nullable=False, default="manual")  # manual | webhook | scheduled
    scm_commit = Column(String(40), nullable=True)
    scm_branch = Column(String(255), nullable=True)
    scm_repository = Column(String(500), nullable=True)

    # Execution
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)

    # Stage results
    stages = Column(JSONB, nullable=False, default=list)  # Stage-by-stage result

    # Security gate results
    secrets_scan_result = Column(String(20), nullable=True)   # pass | fail | skip
    sast_result = Column(String(20), nullable=True)
    policy_gate_result = Column(String(20), nullable=True)
    terraform_plan_result = Column(String(20), nullable=True)
    cost_estimate_delta = Column(Integer, nullable=True)      # USD cents

    # Approval
    approval_required = Column(Boolean, nullable=False, default=True)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    change_record_id = Column(String(100), nullable=True)  # ServiceNow CHG-xxxxxx

    # Artifacts
    plan_artifact_path = Column(String(500), nullable=True)
    log_artifact_path = Column(String(500), nullable=True)

    landing_zone = relationship("LandingZone", back_populates="pipelines")
    stages_detail = relationship("PipelineStage", back_populates="pipeline", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_pipelines_tenant_status", "tenant_id", "status"),
        Index("ix_pipelines_landing_zone", "landing_zone_id"),
    )


class PipelineStage(Base, TimestampMixin):
    """Individual stage within a pipeline execution."""
    __tablename__ = "pipeline_stages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    pipeline_id = Column(UUID(as_uuid=True), ForeignKey("pipelines.id"), nullable=False, index=True)
    stage_name = Column(String(100), nullable=False)
    stage_order = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    output = Column(Text, nullable=True)       # Logs (truncated for storage)
    findings = Column(JSONB, nullable=True)    # Security scan findings

    pipeline = relationship("Pipeline", back_populates="stages_detail")


# ─── Compliance ───────────────────────────────────────────────────────────────

class FindingSeverity(str, PyEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"


class FindingStatus(str, PyEnum):
    OPEN = "open"
    IN_REMEDIATION = "in_remediation"
    SUPPRESSED = "suppressed"
    RESOLVED = "resolved"
    EXCEPTION_APPROVED = "exception_approved"


class ComplianceFinding(Base, TimestampMixin):
    """Security / compliance finding from CSPM, policy engine, or scan."""
    __tablename__ = "compliance_findings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    landing_zone_id = Column(UUID(as_uuid=True), ForeignKey("landing_zones.id"), nullable=True)
    resource_id = Column(UUID(as_uuid=True), ForeignKey("cloud_resources.id"), nullable=True)

    finding_id = Column(String(100), nullable=False)   # External ID e.g. CVE-..., POL-...
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(Enum(FindingSeverity), nullable=False)
    status = Column(Enum(FindingStatus), nullable=False, default=FindingStatus.OPEN)

    # Framework mapping
    framework = Column(String(100), nullable=True)     # "CIS AWS 1.5", "NIST AC-3"
    control_id = Column(String(100), nullable=True)
    remediation_guidance = Column(Text, nullable=True)

    # Detection metadata
    detected_by = Column(String(100), nullable=True)   # "checkov" | "aws-security-hub" | "opa"
    first_detected_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_detected_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    # Suppression / exception
    suppressed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    suppression_reason = Column(Text, nullable=True)
    exception_expires_at = Column(DateTime(timezone=True), nullable=True)

    landing_zone = relationship("LandingZone", back_populates="compliance_findings")

    __table_args__ = (
        Index("ix_findings_tenant_severity", "tenant_id", "severity", "status"),
        Index("ix_findings_landing_zone", "landing_zone_id", "status"),
    )


# ─── Golden Images ────────────────────────────────────────────────────────────

class ImageBuildStatus(str, PyEnum):
    QUEUED = "queued"
    BUILDING = "building"
    SCANNING = "scanning"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    PUBLISHED = "published"
    REJECTED = "rejected"
    DEPRECATED = "deprecated"


class GoldenImage(Base, TimestampMixin):
    """Golden image build record — Packer + Ansible + CIS hardening."""
    __tablename__ = "golden_images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    version = Column(String(50), nullable=False)
    os_family = Column(String(50), nullable=False)   # ubuntu | rhel | windows
    os_version = Column(String(50), nullable=False)
    status = Column(Enum(ImageBuildStatus), nullable=False, default=ImageBuildStatus.QUEUED)

    # Cloud image references after publish
    aws_ami_id = Column(String(100), nullable=True)
    azure_image_id = Column(String(500), nullable=True)
    gcp_image_name = Column(String(255), nullable=True)

    # Compliance
    cis_benchmark_version = Column(String(50), nullable=True)
    cis_score = Column(Integer, nullable=True)   # 0-100
    vulnerability_scan_result = Column(JSONB, nullable=True)
    critical_cve_count = Column(Integer, nullable=True)
    high_cve_count = Column(Integer, nullable=True)

    # Build metadata
    packer_template = Column(Text, nullable=True)
    ansible_playbook = Column(String(255), nullable=True)
    build_log_path = Column(String(500), nullable=True)
    build_started_at = Column(DateTime(timezone=True), nullable=True)
    build_completed_at = Column(DateTime(timezone=True), nullable=True)
    build_duration_seconds = Column(Integer, nullable=True)

    # Approval
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    deprecation_date = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        UniqueConstraint("tenant_id", "name", "version", name="uq_golden_images_version"),
        Index("ix_golden_images_tenant_status", "tenant_id", "status"),
    )


# ─── Change Management ────────────────────────────────────────────────────────

class ChangeStatus(str, PyEnum):
    SUBMITTED = "submitted"
    RISK_REVIEW = "risk_review"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ChangeRecord(Base, TimestampMixin):
    """ITSM change record — synced with ServiceNow."""
    __tablename__ = "change_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    landing_zone_id = Column(UUID(as_uuid=True), ForeignKey("landing_zones.id"), nullable=True)

    # ServiceNow reference
    servicenow_id = Column(String(100), nullable=True, unique=True)  # CHG-204891
    servicenow_url = Column(String(500), nullable=True)

    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    change_type = Column(String(50), nullable=False, default="standard")  # standard | normal | emergency
    risk_level = Column(String(20), nullable=False, default="medium")
    status = Column(Enum(ChangeStatus), nullable=False, default=ChangeStatus.SUBMITTED)

    # People
    requested_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    assigned_to = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Scheduling
    planned_start_at = Column(DateTime(timezone=True), nullable=True)
    planned_end_at = Column(DateTime(timezone=True), nullable=True)
    actual_start_at = Column(DateTime(timezone=True), nullable=True)
    actual_end_at = Column(DateTime(timezone=True), nullable=True)

    # Sync
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    sync_hash = Column(String(64), nullable=True)   # Detect ServiceNow changes

    approvals = relationship("ChangeApproval", back_populates="change_record", cascade="all, delete-orphan")
    landing_zone = relationship("LandingZone", back_populates="change_records")


class ChangeApproval(Base, TimestampMixin):
    """Individual approval step within a change record."""
    __tablename__ = "change_approvals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    change_record_id = Column(UUID(as_uuid=True), ForeignKey("change_records.id"), nullable=False, index=True)
    approver_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approval_step = Column(Integer, nullable=False)   # Ordering
    status = Column(String(20), nullable=False, default="pending")  # pending | approved | rejected
    decision_at = Column(DateTime(timezone=True), nullable=True)
    comment = Column(Text, nullable=True)

    change_record = relationship("ChangeRecord", back_populates="approvals")


# ─── Audit Events ─────────────────────────────────────────────────────────────

class AuditEvent(Base):
    """
    Immutable audit log — append-only, never UPDATE or DELETE.
    Aligns with: SOC 2 CC7, NIST AU-2/3/9/12, ISO 27001 A.12.4
    """
    __tablename__ = "audit_events"

    id = Column(BigInteger, primary_key=True, autoincrement=True)  # Sequential for ordering
    event_uuid = Column(UUID(as_uuid=True), nullable=False, default=gen_uuid, unique=True)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # Timing (UTC only — NIST AU-8)
    occurred_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # What happened
    event_type = Column(String(100), nullable=False)    # "auth.login", "lz.provision", "policy.violation"
    action = Column(String(200), nullable=False)
    outcome = Column(String(20), nullable=False)        # success | failure | partial

    # Who / Where
    actor = Column(String(255), nullable=False)
    actor_ip = Column(String(45), nullable=True)
    actor_user_agent = Column(Text, nullable=True)
    request_id = Column(String(100), nullable=True)

    # What resource was affected
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(String(500), nullable=True)

    # Context
    details = Column(JSONB, nullable=True)
    risk_level = Column(String(20), nullable=True)      # low | medium | high | critical

    # Integrity (tamper detection — NIST AU-9)
    # In production: sign with HSM key
    content_hash = Column(String(64), nullable=True)    # SHA-256 of event content

    user = relationship("User", back_populates="audit_events")

    __table_args__ = (
        Index("ix_audit_tenant_occurred", "tenant_id", "occurred_at"),
        Index("ix_audit_event_type", "tenant_id", "event_type"),
        Index("ix_audit_actor", "actor"),
    )


# ─── IPAM ─────────────────────────────────────────────────────────────────────

class CIDRAllocation(Base, TimestampMixin):
    """IP address space management — prevents conflicts across clouds."""
    __tablename__ = "cidr_allocations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=gen_uuid)
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    landing_zone_id = Column(UUID(as_uuid=True), ForeignKey("landing_zones.id"), nullable=True)

    cidr = Column(String(20), nullable=False)
    network_name = Column(String(255), nullable=False)
    provider = Column(Enum(CloudProvider), nullable=False)
    region = Column(String(100), nullable=False)
    environment = Column(Enum(EnvironmentType), nullable=False)
    is_allocated = Column(Boolean, nullable=False, default=True)
    subnets = Column(JSONB, nullable=False, default=list)
    utilization_pct = Column(Integer, nullable=True)

    __table_args__ = (
        UniqueConstraint("tenant_id", "cidr", name="uq_cidr_allocations"),
    )
