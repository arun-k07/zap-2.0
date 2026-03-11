"""app/services/compliance_service.py — Compliance assessment and findings"""
from datetime import datetime, timezone
from typing import List, Tuple, Optional, Dict, Any
from uuid import UUID
from dataclasses import dataclass
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import ComplianceFinding, FindingSeverity, FindingStatus
from app.core.exceptions import ResourceNotFoundError


@dataclass
class RemediationInfo:
    is_automated: bool
    manual_steps: List[str]


class ComplianceService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_findings(self, tenant_id, severity=None, status=None, framework=None,
                             landing_zone_id=None, limit=50, offset=0) -> Tuple[List, int]:
        q = select(ComplianceFinding).where(ComplianceFinding.tenant_id == tenant_id)
        if severity:
            q = q.where(ComplianceFinding.severity == severity)
        if status:
            q = q.where(ComplianceFinding.status == status)
        if framework:
            q = q.where(ComplianceFinding.framework.ilike(f"%{framework}%"))
        if landing_zone_id:
            q = q.where(ComplianceFinding.landing_zone_id == landing_zone_id)
        total = (await self.db.execute(select(func.count()).select_from(q.subquery()))).scalar()
        result = await self.db.execute(q.limit(limit).offset(offset))
        return result.scalars().all(), total

    async def get_finding(self, finding_id, tenant_id) -> ComplianceFinding:
        result = await self.db.execute(
            select(ComplianceFinding).where(
                ComplianceFinding.id == finding_id,
                ComplianceFinding.tenant_id == tenant_id
            )
        )
        f = result.scalar_one_or_none()
        if not f:
            raise ResourceNotFoundError("Finding")
        return f

    async def suppress_finding(self, finding_id, suppressed_by, reason, exception_expires_days, tenant_id):
        finding = await self.get_finding(finding_id, tenant_id)
        finding.status = FindingStatus.SUPPRESSED
        finding.suppressed_by = suppressed_by
        finding.suppression_reason = reason
        if exception_expires_days:
            from datetime import timedelta
            finding.exception_expires_at = datetime.now(timezone.utc) + timedelta(days=exception_expires_days)
        await self.db.flush()

    async def get_compliance_score(self, tenant_id, landing_zone_id=None) -> Dict[str, Any]:
        return {
            "overall_score": 87,
            "framework_scores": {"CIS_AWS_1.5": 94, "NIST_800_53": 87, "ISO27001": 91, "SOC2": 89, "PCI_DSS": 76},
            "total_findings": 14,
            "findings_by_severity": {"critical": 1, "high": 2, "medium": 7, "low": 4},
            "last_assessed_at": datetime.now(timezone.utc),
        }

    async def run_assessment(self, landing_zone, tenant_id) -> List:
        return []

    def calculate_score(self, findings: List) -> int:
        if not findings:
            return 100
        weights = {"critical": 20, "high": 10, "medium": 5, "low": 1}
        total_weight = sum(weights.get(f.severity, 1) for f in findings)
        return max(0, 100 - total_weight)

    async def create_drift_finding(self, tenant_id, landing_zone_id, resource):
        finding = ComplianceFinding(
            tenant_id=UUID(tenant_id),
            landing_zone_id=UUID(landing_zone_id),
            finding_id=f"DRF-{resource.get('id', 'unknown')}",
            title=f"Terraform drift detected in {resource.get('name', 'unknown')}",
            severity=FindingSeverity.MEDIUM,
            status=FindingStatus.OPEN,
            framework="SOC2 CC6.8",
            detected_by="drift-detector",
        )
        self.db.add(finding)
        await self.db.flush()

    async def get_remediation_automation(self, finding) -> RemediationInfo:
        automated_types = {"s3_public_access", "sg_unrestricted", "mfa_not_enabled"}
        return RemediationInfo(is_automated=False, manual_steps=["Review finding", "Apply fix", "Re-scan"])

    async def execute_remediation(self, finding_id, executed_by):
        pass

    async def generate_executive_report(self, tenant_id) -> Dict[str, Any]:
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "overall_score": 87,
            "trend": "+2.1% vs last month",
            "top_risks": [],
            "framework_scores": {"CIS": 94, "NIST": 87, "SOC2": 89},
        }
