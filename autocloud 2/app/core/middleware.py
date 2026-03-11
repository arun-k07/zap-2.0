"""
Enterprise Middleware Stack

SecurityHeadersMiddleware  — OWASP / NIST SC-8
RequestIdMiddleware        — Distributed tracing correlation
AuditLoggingMiddleware     — SOC 2 CC7, NIST AU-12 (immutable audit trail)
RateLimitMiddleware        — NIST SC-5 (DoS protection)
"""

import time
import uuid
from collections import defaultdict
from typing import Callable

import structlog
from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import settings

log = structlog.get_logger(__name__)


# ─── Security Headers Middleware ──────────────────────────────────────────────

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Inject security response headers on every response.

    OWASP Secure Headers Project
    NIST 800-53 SC-8 (Transmission Confidentiality and Integrity)
    CIS Controls 9.x
    """

    SECURITY_HEADERS = {
        # Prevent MIME type sniffing
        "X-Content-Type-Options": "nosniff",
        # Clickjacking protection
        "X-Frame-Options": "DENY",
        # Legacy XSS protection (belt + suspenders)
        "X-XSS-Protection": "1; mode=block",
        # Referrer policy — limit info leakage
        "Referrer-Policy": "strict-origin-when-cross-origin",
        # Permissions policy — disable unused browser features
        "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
        # Content Security Policy
        "Content-Security-Policy": (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "font-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none';"
        ),
        # HSTS — enforce HTTPS for 1 year + subdomains
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains; preload",
        # Prevent caching of sensitive API responses
        "Cache-Control": "no-store, no-cache, must-revalidate, private",
        "Pragma": "no-cache",
    }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        for header, value in self.SECURITY_HEADERS.items():
            response.headers[header] = value
        # Remove server identification headers (information disclosure)
        # MutableHeaders has no .pop() — use del with guard instead
        if "server" in response.headers:
            del response.headers["server"]
        if "x-powered-by" in response.headers:
            del response.headers["x-powered-by"]
        return response


# ─── Request ID Middleware ────────────────────────────────────────────────────

class RequestIdMiddleware(BaseHTTPMiddleware):
    """
    Inject unique request ID into request state and response headers.
    Enables end-to-end distributed tracing correlation.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Honor upstream ID if present (from load balancer / API gateway)
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id

        # Bind to structlog context for all log lines in this request
        structlog.contextvars.bind_contextvars(request_id=request_id)

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


# ─── Audit Logging Middleware ─────────────────────────────────────────────────

class AuditLoggingMiddleware(BaseHTTPMiddleware):
    """
    Immutable audit log for every API request.

    Captures: actor, action, resource, result, IP, timestamp, duration.
    Logs are structured JSON → shipped to SIEM.

    SOC 2 CC7.2, CC7.3
    NIST 800-53 AU-2, AU-3, AU-12
    ISO 27001 A.12.4
    """

    # Paths that don't need audit logging (health probes, metrics)
    SKIP_PATHS = {"/healthz", "/readyz", "/internal/metrics"}

    # Sensitive fields to redact from logs
    SENSITIVE_HEADERS = {"authorization", "cookie", "x-api-key"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        start_time = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # Extract actor identity (from JWT claims if available)
        actor = getattr(request.state, "user_id", "anonymous")
        tenant_id = getattr(request.state, "tenant_id", None)

        # Redact sensitive headers
        safe_headers = {
            k: "***REDACTED***" if k.lower() in self.SENSITIVE_HEADERS else v
            for k, v in dict(request.headers).items()
        }

        # Get real client IP (behind reverse proxy)
        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or request.headers.get("X-Real-IP")
            or (request.client.host if request.client else "unknown")
        )

        audit_record = {
            "audit_event": "api_request",   # FIX: renamed from "event" to avoid
                                             # collision with structlog's event arg
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "request_id": getattr(request.state, "request_id", None),
            "actor": actor,
            "tenant_id": tenant_id,
            "method": request.method,
            "path": request.url.path,
            "query": str(request.query_params) if request.query_params else None,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "client_ip": client_ip,
            "user_agent": request.headers.get("User-Agent"),
            "outcome": "success" if response.status_code < 400 else "failure",
        }

        # Log at appropriate level based on outcome
        if response.status_code >= 500:
            log.error("audit", **audit_record)
        elif response.status_code >= 400:
            log.warning("audit", **audit_record)
        else:
            log.info("audit", **audit_record)

        return response


# ─── Rate Limit Middleware ────────────────────────────────────────────────────

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-process token bucket rate limiter.

    NOTE: For multi-instance deployments, replace with Redis-backed
    rate limiter (e.g., slowapi with Redis) for shared state.

    NIST 800-53 SC-5 (Denial of Service Protection)
    """

    def __init__(self, app: ASGIApp, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.calls = calls
        self.period = period
        # {ip: [(timestamp, count)]}
        self._buckets: dict = defaultdict(list)

    SKIP_PATHS = {"/healthz", "/readyz", "/internal/metrics"}

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in self.SKIP_PATHS:
            return await call_next(request)

        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else "unknown")
        )

        now = time.time()
        window_start = now - self.period

        # Clean old entries
        self._buckets[client_ip] = [
            ts for ts in self._buckets[client_ip] if ts > window_start
        ]

        if len(self._buckets[client_ip]) >= self.calls:
            log.warning(
                "rate_limit_exceeded",
                client_ip=client_ip,
                path=request.url.path,
                request_id=getattr(request.state, "request_id", None),
            )
            remaining = 0
            retry_after = int(self._buckets[client_ip][0] + self.period - now)
            response = JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "message": f"Rate limit of {self.calls} requests per {self.period}s exceeded",
                    "retry_after": retry_after,
                },
            )
            response.headers["X-RateLimit-Limit"] = str(self.calls)
            response.headers["X-RateLimit-Remaining"] = str(remaining)
            response.headers["Retry-After"] = str(retry_after)
            return response

        self._buckets[client_ip].append(now)
        remaining = self.calls - len(self._buckets[client_ip])

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
