"""
Application Configuration
All secrets MUST come from environment variables or Vault — never hardcoded.
Aligns with: NIST 800-53 CM-6, CIS Controls 3.x, SOC 2 CC6.1
"""

from functools import lru_cache
from typing import List, Optional

from pydantic import AnyHttpUrl, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",  # Ignore unknown env vars (e.g. Docker-injected vars)
    )

    # ── App Identity ───────────────────────────────────────────────────────────
    APP_NAME: str = "AutoCloud"
    APP_VERSION: str = "3.0.0"
    ENVIRONMENT: str = "production"  # production | staging | development
    DEBUG: bool = False

    # ── Security ──────────────────────────────────────────────────────────────
    # JWT — supports both HS256 (dev) and RS256 (prod) algorithms
    JWT_ALGORITHM: str = "RS256"

    # HS256 — simple shared secret for development
    JWT_SECRET_KEY: Optional[str] = None

    # RS256 — asymmetric key paths for production
    JWT_PRIVATE_KEY_PATH: str = "/run/secrets/jwt_private.pem"
    JWT_PUBLIC_KEY_PATH: str = "/run/secrets/jwt_public.pem"

    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30          # Short-lived (NIST AC-12)
    JWT_REFRESH_TOKEN_EXPIRE_HOURS: int = 8            # Bounded to working day
    JWT_AUDIENCE: str = "autocloud-api"
    JWT_ISSUER: str = "autocloud-auth"

    # MFA enforcement (NIST IA-2, CIS 1.10)
    MFA_REQUIRED: bool = True
    MFA_GRACE_PERIOD_HOURS: int = 0                    # No grace period in prod

    # Session hardening
    SESSION_COOKIE_SECURE: bool = True
    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "strict"

    # Rate limiting (NIST SC-5)
    RATE_LIMIT_CALLS: int = 100
    RATE_LIMIT_PERIOD: int = 60  # seconds

    # Allowed hosts & CORS
    ALLOWED_HOSTS: List[str] = ["api.cloudplatform.internal", "localhost"]
    CORS_ORIGINS: List[str] = ["https://cloudplatform.internal"]

    # ── Database ──────────────────────────────────────────────────────────────
    DATABASE_URL: PostgresDsn = "postgresql+asyncpg://cp_user:changeme@localhost:5432/cloudplatform"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_ECHO: bool = False  # Never True in production — leaks sensitive data

    # ── Redis ─────────────────────────────────────────────────────────────────
    REDIS_URL: RedisDsn = "redis://:changeme@localhost:6379/0"
    REDIS_CACHE_TTL: int = 300  # seconds

    # ── Celery ────────────────────────────────────────────────────────────────
    CELERY_BROKER_URL: str = "redis://:changeme@localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://:changeme@localhost:6379/2"
    CELERY_TASK_SERIALIZER: str = "json"
    CELERY_RESULT_SERIALIZER: str = "json"
    CELERY_ACCEPT_CONTENT: List[str] = ["json"]
    CELERY_TASK_SOFT_TIME_LIMIT: int = 3600  # 1 hour
    CELERY_TASK_TIME_LIMIT: int = 7200       # 2 hours hard limit

    # ── HashiCorp Vault ───────────────────────────────────────────────────────
    VAULT_URL: str = "https://vault.internal:8200"
    VAULT_ROLE_ID: str = ""
    VAULT_SECRET_ID: str = ""
    VAULT_MOUNT_POINT: str = "secret"
    VAULT_ENGINE: str = "kv-v2"

    # ── Cloud Provider Credentials (via Vault in prod) ─────────────────────────
    AWS_DEFAULT_REGION: str = "us-east-1"
    # AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY — from Vault or IAM role
    AZURE_TENANT_ID: Optional[str] = None
    AZURE_CLIENT_ID: Optional[str] = None
    # AZURE_CLIENT_SECRET — from Vault
    GCP_PROJECT_ID: Optional[str] = None
    # GOOGLE_APPLICATION_CREDENTIALS — from Vault

    # ── ITSM / ServiceNow ─────────────────────────────────────────────────────
    SERVICENOW_URL: Optional[str] = None
    SERVICENOW_USER: Optional[str] = None
    # SERVICENOW_PASSWORD — from Vault
    SERVICENOW_CHANGE_TABLE: str = "change_request"
    SERVICENOW_SYNC_INTERVAL_SECONDS: int = 30

    # ── SIEM / Logging ────────────────────────────────────────────────────────
    SIEM_ENDPOINT: Optional[str] = None
    SIEM_API_KEY_SECRET: str = "siem/api_key"  # Vault path
    AUDIT_LOG_RETENTION_DAYS: int = 365        # NIST AU-11, SOC 2 CC7

    # ── Source Control ────────────────────────────────────────────────────────
    GITHUB_APP_ID: Optional[str] = None
    GITLAB_URL: Optional[str] = "https://gitlab.com"
    GITLAB_TOKEN: Optional[str] = None
    GITLAB_DEFAULT_GROUP: Optional[str] = "cloudplatform-iac"
    AZURE_DEVOPS_ORG: Optional[str] = None

    # ── Terraform ─────────────────────────────────────────────────────────────
    TERRAFORM_BINARY: str = "/usr/local/bin/terraform"
    TERRAFORM_WORKING_DIR: str = "/var/cloudplatform/terraform"
    TERRAFORM_BACKEND_BUCKET: str = ""
    TERRAFORM_STATE_ENCRYPTION: bool = True
    TERRAFORM_TEMPLATE_DIR: str = "/app/terraform_templates"

    # ── Compliance ────────────────────────────────────────────────────────────
    COMPLIANCE_FRAMEWORKS: List[str] = ["CIS_AWS_1.5", "NIST_800_53", "SOC2", "ISO27001"]
    DRIFT_CHECK_INTERVAL_MINUTES: int = 60
    POLICY_ENGINE_URL: str = "http://opa:8181"

    # ── Observability ─────────────────────────────────────────────────────────
    OTEL_ENABLED: bool = False  # Disabled until opentelemetry >= 0.46b0 is used
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://otel-collector:4317"
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"  # json | console

    # ── Encryption ────────────────────────────────────────────────────────────
    DATA_ENCRYPTION_KEY_ID: str = ""
    ENCRYPTION_ALGORITHM: str = "AES-256-GCM"

    # ── Splunk / SIEM
    SPLUNK_HEC_URL: Optional[str] = None
    SPLUNK_HEC_TOKEN: str = ""
    SPLUNK_INDEX: str = "autocloud"
    SPLUNK_SOURCE: str = "autocloud:api"
    SPLUNK_SOURCETYPE: str = "_json"
    SPLUNK_VERIFY_SSL: bool = True

    # ── Multi-tenancy ─────────────────────────────────────────────────────────
    MULTI_TENANT: bool = True
    MAX_TENANTS: int = 500

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"production", "staging", "development", "test"}
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}")
        return v

    @field_validator("DEBUG")
    @classmethod
    def no_debug_in_production(cls, v: bool, info) -> bool:
        if v and info.data.get("ENVIRONMENT") == "production":
            raise ValueError("DEBUG must be False in production")
        return v

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @property
    def database_url_str(self) -> str:
        return str(self.DATABASE_URL)

    @property
    def jwt_signing_key(self) -> str:
        """Returns the appropriate signing key based on algorithm."""
        if self.JWT_ALGORITHM == "HS256":
            if not self.JWT_SECRET_KEY:
                raise ValueError("JWT_SECRET_KEY must be set when using HS256")
            return self.JWT_SECRET_KEY
        # RS256 — read private key from file
        with open(self.JWT_PRIVATE_KEY_PATH, "r") as f:
            return f.read()

    @property
    def jwt_verify_key(self) -> str:
        """Returns the appropriate verification key based on algorithm."""
        if self.JWT_ALGORITHM == "HS256":
            if not self.JWT_SECRET_KEY:
                raise ValueError("JWT_SECRET_KEY must be set when using HS256")
            return self.JWT_SECRET_KEY
        # RS256 — read public key from file
        with open(self.JWT_PUBLIC_KEY_PATH, "r") as f:
            return f.read()


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
