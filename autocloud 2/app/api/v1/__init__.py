from fastapi import APIRouter

from app.api.v1.endpoints.auth import router as auth_router
from app.api.v1.endpoints.landing_zones import router as landing_zones_router
from app.api.v1.endpoints.compliance import router as compliance_router
from app.api.v1.endpoints.ipam import router as ipam_router
from app.api.v1.endpoints.provisioning import router as provisioning_router

router = APIRouter()

router.include_router(auth_router)
router.include_router(landing_zones_router)
router.include_router(compliance_router)
router.include_router(ipam_router)
router.include_router(provisioning_router)
