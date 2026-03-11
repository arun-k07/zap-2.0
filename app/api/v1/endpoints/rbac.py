"""
Identity & RBAC API
Role definitions, permission matrix, user-role assignments
"""
import structlog
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.v1.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.models import Role, UserRole, User

log = structlog.get_logger(__name__)
router = APIRouter(prefix="/rbac", tags=["Identity & RBAC"])

PERMISSION_MATRIX = [
    ["Provision Landing Zone", "✓", "✓", "—", "—", "—", "—"],
    ["Approve Changes (PROD)", "✓", "✗", "✓", "—", "—", "—"],
    ["Manage IAM Roles", "✓", "◐", "✓", "—", "—", "—"],
    ["View Compliance Reports", "✓", "✓", "✓", "◐", "◐", "✓"],
    ["Generate Terraform", "✓", "✓", "—", "◐", "—", "—"],
    ["Manage Golden Images", "✓", "✓", "✓", "—", "—", "—"],
    ["Approve Images", "✓", "✗", "✓", "—", "—", "—"],
    ["View Cost Reports", "✓", "✓", "—", "✓", "✓", "✓"],
    ["Set Budget Alerts", "✓", "—", "—", "—", "✓", "—"],
    ["Edit Policies (OPA)", "✓", "◐", "✓", "—", "—", "—"],
    ["View Audit Logs", "✓", "—", "✓", "—", "—", "✓"],
    ["Manage Integrations", "✓", "◐", "—", "—", "—", "—"],
    ["Deploy to PROD", "✓", "✓", "—", "✗", "—", "—"],
    ["Deploy to STAGING", "✓", "✓", "—", "✓", "—", "—"],
    ["Self-Service Catalog", "✓", "✓", "—", "✓", "—", "✓"],
]

ROLE_CARDS = [
    {"role": "Platform Admin", "users": 2, "desc": "Full platform control, break-glass", "color": "#EF4444"},
    {"role": "Platform Engineer", "users": 8, "desc": "IaC, pipeline, landing zone management", "color": "#0066FF"},
    {"role": "Security Lead", "users": 3, "desc": "Policy, compliance, approval authority", "color": "#8B5CF6"},
    {"role": "AppDev", "users": 34, "desc": "Self-service catalog, staging deploys", "color": "#00C4A0"},
    {"role": "FinOps", "users": 4, "desc": "Cost visibility, budget management", "color": "#F59E0B"},
    {"role": "Read Only", "users": 21, "desc": "View dashboards and reports only", "color": "#3D5A80"},
]


@router.get("/matrix")
async def get_permission_matrix(
    current_user=Depends(require_permission("iam:read")),
):
    """Return the RBAC permission matrix for all roles."""
    return {
        "headers": ["Platform Admin", "Platform Engineer", "Security Lead", "AppDev", "FinOps", "Read Only"],
        "rows": PERMISSION_MATRIX,
    }


@router.get("/roles")
async def list_roles(
    current_user=Depends(require_permission("iam:read")),
    db: AsyncSession = Depends(get_db),
):
    """List roles with user counts."""
    try:
        q = select(Role).where(Role.tenant_id == current_user.tenant_id)
        result = await db.execute(q)
        roles = result.scalars().all()
        if roles:
            return [
                {
                    "role": r.name,
                    "users": 0,
                    "desc": r.description or "",
                    "color": "#0066FF",
                }
                for r in roles
            ]
    except Exception:
        pass
    return ROLE_CARDS


@router.get("/users")
async def list_users(
    current_user=Depends(require_permission("iam:read")),
    db: AsyncSession = Depends(get_db),
):
    """List users with their roles."""
    try:
        q = select(User).where(User.tenant_id == current_user.tenant_id).limit(100)
        result = await db.execute(q)
        users = result.scalars().all()
        return [
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "status": u.status.value if hasattr(u.status, "value") else u.status,
                "mfa_enabled": u.mfa_enabled,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    except Exception:
        return []
