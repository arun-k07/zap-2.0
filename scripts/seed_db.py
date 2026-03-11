#!/usr/bin/env python3
"""
AutoCloud — Database Seed Script
Creates initial tenant, roles, and admin user on first run.
Idempotent — safe to re-run.
"""
import asyncio
import os
import sys
import uuid

sys.path.insert(0, "/app")

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import select

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+asyncpg://ac_user:changeme@postgres:5432/autocloud",
)

ADMIN_EMAIL    = os.environ.get("SEED_ADMIN_EMAIL",    "admin@autocloud.dev")
ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", "AutoCloud@2024!")
ADMIN_NAME     = os.environ.get("SEED_ADMIN_NAME",     "Platform Admin")


async def seed():
    engine = create_async_engine(DATABASE_URL, echo=False)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    from app.db.base import Base
    from app.models.models import Tenant, User, UserStatus, Role, UserRole
    from app.core.security import hash_password

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with Session() as db:
        # ── Tenant ──────────────────────────────────────────────────────────
        result = await db.execute(select(Tenant).where(Tenant.slug == "default"))
        tenant = result.scalar_one_or_none()
        if not tenant:
            tenant = Tenant(
                id=uuid.uuid4(),
                name="Default Organisation",
                slug="default",
                plan="enterprise",
                status="active",
                compliance_frameworks=["CIS_AWS_1.5", "NIST_800_53", "SOC2"],
                metadata_={},
            )
            db.add(tenant)
            await db.flush()
            print(f"[seed] Created tenant: {tenant.name} ({tenant.id})")
        else:
            print(f"[seed] Tenant exists: {tenant.name}")

        # ── Roles ────────────────────────────────────────────────────────────
        role_defs = [
            ("platform_admin",    "Full platform access"),
            ("platform_engineer", "Infrastructure provisioning"),
            ("security_lead",     "Compliance and security oversight"),
            ("app_developer",     "Application developer access"),
            ("finops",            "Cost management access"),
            ("read_only",         "Read-only access"),
        ]
        role_map = {}
        for rname, rdesc in role_defs:
            result = await db.execute(
                select(Role).where(Role.tenant_id == tenant.id, Role.name == rname)
            )
            role = result.scalar_one_or_none()
            if not role:
                role = Role(
                    id=uuid.uuid4(),
                    tenant_id=tenant.id,
                    name=rname,
                    description=rdesc,
                    is_system_role=True,
                    permissions=[],
                )
                db.add(role)
                await db.flush()
                print(f"[seed] Created role: {rname}")
            role_map[rname] = role

        # ── Admin User ───────────────────────────────────────────────────────
        result = await db.execute(
            select(User).where(User.email == ADMIN_EMAIL.lower())
        )
        admin = result.scalar_one_or_none()
        if not admin:
            admin = User(
                id=uuid.uuid4(),
                tenant_id=tenant.id,
                email=ADMIN_EMAIL.lower(),
                hashed_password=hash_password(ADMIN_PASSWORD),
                full_name=ADMIN_NAME,
                status=UserStatus.ACTIVE,
                mfa_enabled=False,
                failed_login_count=0,
            )
            db.add(admin)
            await db.flush()

            user_role = UserRole(
                id=uuid.uuid4(),
                user_id=admin.id,
                role_id=role_map["platform_admin"].id,
            )
            db.add(user_role)
            await db.flush()

            print(f"[seed] ✅ Admin user created: {ADMIN_EMAIL}")
            print(f"[seed] 🔑 Password: {ADMIN_PASSWORD}")
        else:
            print(f"[seed] Admin user already exists: {ADMIN_EMAIL}")

        await db.commit()

    await engine.dispose()
    print("[seed] ✅ Seeding complete.")


if __name__ == "__main__":
    asyncio.run(seed())
