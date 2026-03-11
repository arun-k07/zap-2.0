#!/usr/bin/env python3
"""
Seed script — creates the default admin user and tenant.
Run: docker exec autocloud-api python /app/scripts/seed_admin.py
"""
import asyncio
import sys
import os

sys.path.insert(0, "/app")

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import select
from app.models.models import Tenant, User, Role, UserRole
from app.core.security import hash_password
import uuid
from datetime import datetime, timezone

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://ac_user:changeme@postgres:5432/autocloud")

engine = create_async_engine(DATABASE_URL, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

ADMIN_EMAIL = "admin@autocloud.local"
ADMIN_PASSWORD = "Admin@AutoCloud123!"


async def seed():
    async with SessionLocal() as db:
        # Check if already seeded
        result = await db.execute(select(User).where(User.email == ADMIN_EMAIL))
        if result.scalar_one_or_none():
            print(f"Admin user already exists: {ADMIN_EMAIL}")
            return

        # Create tenant
        tenant = Tenant(
            id=uuid.uuid4(),
            name="AutoCloud Demo",
            slug="default",
            plan="enterprise",
            status="active",
            compliance_frameworks=["CIS_AWS_1.5", "NIST_800_53", "SOC2"],
            metadata_={},
        )
        db.add(tenant)
        await db.flush()

        # Create role
        role = Role(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            name="platform_admin",
            description="Platform Administrator",
            permissions=["lz:create", "lz:read", "compliance:read", "ipam:read", "ipam:write"],
            is_system_role=True,
        )
        db.add(role)
        await db.flush()

        # Create admin user
        user = User(
            id=uuid.uuid4(),
            tenant_id=tenant.id,
            email=ADMIN_EMAIL,
            hashed_password=hash_password(ADMIN_PASSWORD),
            full_name="AutoCloud Admin",
            status="active",
            mfa_enabled=False,
            failed_login_count=0,
        )
        db.add(user)
        await db.flush()

        # Assign role
        user_role = UserRole(
            id=uuid.uuid4(),
            user_id=user.id,
            role_id=role.id,
        )
        db.add(user_role)
        await db.commit()

        print(f"✅ Created admin user: {ADMIN_EMAIL}")
        print(f"   Password: {ADMIN_PASSWORD}")
        print(f"   Tenant: {tenant.name} ({tenant.id})")


if __name__ == "__main__":
    asyncio.run(seed())
