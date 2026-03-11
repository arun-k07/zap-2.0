"""
FinOps & Cost API
Cloud spend summary, by-service breakdown, tagging compliance, savings
"""
import structlog
from fastapi import APIRouter, Depends
from app.api.v1.deps import get_current_user, require_permission

log = structlog.get_logger(__name__)
router = APIRouter(prefix="/finops", tags=["FinOps & Cost"])


@router.get("/summary")
async def get_cost_summary(
    current_user=Depends(require_permission("finops:read")),
):
    """Return FinOps KPI tiles and provider breakdown."""
    return {
        "kpis": [
            {"label": "MTD Spend", "value": "$51,000", "delta": "+8% vs last month", "dir": "down"},
            {"label": "Forecasted EOM", "value": "$74,200", "delta": "Budget: $80k", "dir": "up"},
            {"label": "Savings Opportunities", "value": "$9,800", "delta": "14 items", "dir": "up"},
            {"label": "Untagged Resources", "value": "19", "delta": "Policy violation", "dir": "down"},
            {"label": "Committed Use Coverage", "value": "71%", "delta": "+3% QoQ", "dir": "up"},
            {"label": "RI Utilization", "value": "88%", "delta": "-2% from target", "dir": "neutral"},
        ],
        "by_provider": [
            {"provider": "AWS", "spend": "$28,400", "pct": "56%", "color": "#FF9900"},
            {"provider": "Azure", "spend": "$14,100", "pct": "28%", "color": "#0078D4"},
            {"provider": "GCP", "spend": "$8,500", "pct": "16%", "color": "#34A853"},
        ],
        "tagging_compliance": [
            {"tag": "Environment", "pct": 100, "color": "#10B981"},
            {"tag": "BusinessUnit", "pct": 97, "color": "#10B981"},
            {"tag": "CostCenter", "pct": 91, "color": "#00C4A0"},
            {"tag": "DataClass", "pct": 84, "color": "#F59E0B"},
            {"tag": "Owner", "pct": 76, "color": "#F59E0B"},
        ]
    }


@router.get("/spend")
async def get_spend_by_service(
    current_user=Depends(require_permission("finops:read")),
):
    """Return spend breakdown by service category."""
    return [
        {"service": "Compute", "pct": 42, "amt": "$21,420", "color": "#0066FF"},
        {"service": "Storage", "pct": 18, "amt": "$9,180", "color": "#00C4A0"},
        {"service": "Network", "pct": 15, "amt": "$7,650", "color": "#8B5CF6"},
        {"service": "Database", "pct": 12, "amt": "$6,120", "color": "#F59E0B"},
        {"service": "Security", "pct": 8, "amt": "$4,080", "color": "#10B981"},
        {"service": "Other", "pct": 5, "amt": "$2,550", "color": "#3D5A80"},
    ]


@router.get("/savings")
async def get_savings_opportunities(
    current_user=Depends(require_permission("finops:read")),
):
    """Return identified cost savings opportunities."""
    return [
        {"type": "Right-sizing", "resource": "19x EC2 t3.xlarge → t3.large", "saving": "$2,280/mo", "effort": "low"},
        {"type": "Idle resources", "resource": "4x unattached EBS volumes", "saving": "$340/mo", "effort": "low"},
        {"type": "Reserved Instances", "resource": "8x on-demand m5.large → 1yr RI", "saving": "$4,200/mo", "effort": "medium"},
        {"type": "Spot optimization", "resource": "Dev/staging workloads", "saving": "$1,800/mo", "effort": "medium"},
        {"type": "Storage tiering", "resource": "S3 lifecycle rules to Glacier", "saving": "$680/mo", "effort": "low"},
        {"type": "Cross-region traffic", "resource": "Consolidate us-east-1 → eu-west-1", "saving": "$500/mo", "effort": "high"},
    ]
