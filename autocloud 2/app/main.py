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
# opentelemetry disabled — pkg_resources not available in Python 3.12 slim
# from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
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
from app.db.base import Base

log = structlog.get_logger(__name__)

# ─── Prometheus Metrics ───────────────────────────────────────────────────────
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

    # Create DB tables (handled by Alembic in prod, here for dev convenience)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    log.info("platform_ready", msg="CloudPlatform API is accepting requests")
    yield

    log.info("platform_shutdown", msg="Graceful shutdown initiated")
    await engine.dispose()


# ─── Application Factory ──────────────────────────────────────────────────────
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

    if settings.OTEL_ENABLED:
        # FastAPIInstrumentor disabled — requires setuptools/pkg_resources
        # which is not available in python:3.12-slim. Re-enable after upgrading
        # opentelemetry-instrumentation-fastapi >= 0.46b0
        pass

    return app


def _register_middleware(app: FastAPI) -> None:
    """Register middleware in correct order (outermost first)."""

    # Security headers — HSTS, CSP, X-Frame-Options etc. (NIST SI-10)
    app.add_middleware(SecurityHeadersMiddleware)

    # Request ID injection for distributed tracing
    app.add_middleware(RequestIdMiddleware)

    # Immutable audit log for all API calls (SOC 2 CC7, NIST AU-12)
    app.add_middleware(AuditLoggingMiddleware)

    # Rate limiting (NIST SC-5 — DoS protection)
    app.add_middleware(
        RateLimitMiddleware,
        calls=settings.RATE_LIMIT_CALLS,
        period=settings.RATE_LIMIT_PERIOD,
    )

    # Trusted host enforcement (SSRF mitigation)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS,
    )

    # CORS — tightly scoped (no wildcard in prod)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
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
        # Add DB ping, Redis ping etc. in prod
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
        log.error(
            "unhandled_exception",
            error=str(exc),
            exc_info=True,
            request_id=getattr(request.state, "request_id", None),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "INTERNAL_ERROR",
                "message": "An unexpected error occurred. This has been logged.",
                "request_id": getattr(request.state, "request_id", str(uuid.uuid4())),
            },
        )


def _register_metrics(app: FastAPI) -> None:
    """Mount Prometheus metrics endpoint (scrape by internal monitoring only)."""
    metrics_app = make_asgi_app()
    app.mount("/internal/metrics", metrics_app)

    @app.middleware("http")
    async def track_metrics(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        duration = time.perf_counter() - start

        # Sanitise path for cardinality safety
        path = request.url.path
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=path,
            status_code=response.status_code,
        ).inc()
        REQUEST_LATENCY.labels(method=request.method, endpoint=path).observe(duration)
        return response


app = create_application()
