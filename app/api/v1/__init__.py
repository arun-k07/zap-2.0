"""
API v1 Router — all endpoint routers
"""
from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.landing_zones import router as lz_router
from app.api.v1.endpoints.compliance import router as compliance_router
from app.api.v1.endpoints.ipam import router as ipam_router
from app.api.v1.endpoints.provisioning import router as provisioning_router
from app.api.v1.endpoints.dashboard import router as dashboard_router
from app.api.v1.endpoints.pipelines import router as pipelines_router
from app.api.v1.endpoints.images import router as images_router
from app.api.v1.endpoints.finops import router as finops_router
from app.api.v1.endpoints.audit import router as audit_router
from app.api.v1.endpoints.changes import router as changes_router
from app.api.v1.endpoints.assets import router as assets_router
from app.api.v1.endpoints.terraform import router as terraform_router
from app.api.v1.endpoints.rbac import router as rbac_router

router = APIRouter()

router.include_router(auth_router)
router.include_router(lz_router)
router.include_router(compliance_router)
router.include_router(ipam_router)
router.include_router(provisioning_router)
router.include_router(dashboard_router)
router.include_router(pipelines_router)
router.include_router(images_router)
router.include_router(finops_router)
router.include_router(audit_router)
router.include_router(changes_router)
router.include_router(assets_router)
router.include_router(terraform_router)
router.include_router(rbac_router)
