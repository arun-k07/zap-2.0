"""
AutoCloud — Enterprise Cloud Automation Platform
FastAPI Application Entry Point

Security: OWASP Top 10 mitigated | NIST 800-53 compliant design
Frameworks: CIS, NIST CSF, ISO 27001, SOC 2, PCI-DSS
"""

import time
import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, make_asgi_app

from app.api.v1 import router as api_v1_router
from app.core.config import settings
from app.core.exceptions import PlatformException
from app.core.logging import configure_logging
from app.core.middleware import (
    AuditLoggingMiddleware,
    RateLimitMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)
from app.db.session import engine
from app.db.base import Base  # noqa — imports models too

log = structlog.get_logger(__name__)

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup and shutdown hooks."""
    configure_logging()
    log.info(
        "platform_starting",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        debug=settings.DEBUG,
    )

    # Create DB tables (Alembic handles migrations in prod)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed default admin if not present
    await _seed_default_admin()

    log.info("platform_ready", msg="AutoCloud API is accepting requests")
    yield

    log.info("platform_shutdown", msg="Graceful shutdown initiated")
    await engine.dispose()


async def _seed_default_admin():
    """Create default admin user on first start."""
    from app.db.session import async_session_factory
    from app.models.models import User, Tenant, Role, UserRole
    from app.core.security import hash_password
    from sqlalchemy import select
    import uuid

    ADMIN_EMAIL = "admin@autocloud.local"
    ADMIN_PASSWORD = "Admin@AutoCloud123!"

    try:
        async with async_session_factory() as db:
            existing = await db.execute(select(User).where(User.email == ADMIN_EMAIL))
            if existing.scalar_one_or_none():
                log.info("admin_user_exists", email=ADMIN_EMAIL)
                return

            tenant = Tenant(
                id=uuid.uuid4(), name="AutoCloud Demo", slug="default",
                plan="enterprise", status="active",
                compliance_frameworks=["CIS_AWS_1.5", "NIST_800_53", "SOC2"],
                metadata_={},
            )
            db.add(tenant)
            await db.flush()

            role = Role(
                id=uuid.uuid4(), tenant_id=tenant.id,
                name="platform_admin", description="Platform Administrator",
                permissions=["lz:create", "lz:read", "compliance:read", "ipam:read", "ipam:write"],
                is_system_role=True,
            )
            db.add(role)
            await db.flush()

            user = User(
                id=uuid.uuid4(), tenant_id=tenant.id,
                email=ADMIN_EMAIL,
                hashed_password=hash_password(ADMIN_PASSWORD),
                full_name="AutoCloud Admin",
                status="active", mfa_enabled=False, failed_login_count=0,
            )
            db.add(user)
            await db.flush()

            user_role = UserRole(id=uuid.uuid4(), user_id=user.id, role_id=role.id)
            db.add(user_role)
            await db.commit()

            log.info("admin_user_created", email=ADMIN_EMAIL, tenant=str(tenant.id))
    except Exception as exc:
        log.warning("admin_seed_failed", error=str(exc))


def create_application() -> FastAPI:
    app = FastAPI(
        title="AutoCloud — Enterprise Cloud Automation Platform",
        description=(
            "AutoCloud: Self-service cloud provisioning, IPAM, compliance automation, "
            "and DevSecOps platform for regulated enterprises."
        ),
        version=settings.APP_VERSION,
        docs_url="/api/docs" if settings.DEBUG else None,
        redoc_url="/api/redoc" if settings.DEBUG else None,
        openapi_url="/api/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
    )

    _register_middleware(app)
    _register_routes(app)
    _register_exception_handlers(app)
    _register_metrics(app)

    return app


def _register_middleware(app: FastAPI) -> None:
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(AuditLoggingMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        calls=settings.RATE_LIMIT_CALLS,
        period=settings.RATE_LIMIT_PERIOD,
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "X-RateLimit-Remaining"],
    )


def _register_routes(app: FastAPI) -> None:
    app.include_router(api_v1_router, prefix="/api/v1")

    @app.get("/healthz", include_in_schema=False)
    async def health_check():
        return {"status": "ok", "version": settings.APP_VERSION}

    @app.get("/readyz", include_in_schema=False)
    async def readiness_check():
        return {"status": "ready"}


def _register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(PlatformException)
    async def platform_exception_handler(request: Request, exc: PlatformException):
        log.warning(
            "platform_exception",
            error_code=exc.error_code,
            message=exc.message,
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "message": exc.message,
                "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        log.error("unhandled_exception", error=str(exc), exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. This has been logged.",
                "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
            },
        )


def _register_metrics(app: FastAPI) -> None:
    metrics_app = make_asgi_app()
    app.mount("/internal/metrics", metrics_app)

    @app.middleware("http")
    async def track_metrics(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start
        path = request.url.path
        REQUEST_COUNT.labels(method=request.method, endpoint=path, status_code=response.status_code).inc()
        REQUEST_LATENCY.labels(method=request.method, endpoint=path).observe(duration)
        return response


app = create_application()
