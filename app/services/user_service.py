"""app/services/user_service.py — User management"""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import User, UserRole
from app.core.exceptions import ResourceNotFoundError


class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.email == email.lower()))
        return result.scalar_one_or_none()

    async def get_by_id(self, user_id) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == UUID(str(user_id))))
        return result.scalar_one_or_none()

    async def get_user_roles(self, user_id):
        from sqlalchemy.orm import selectinload
        result = await self.db.execute(
            select(UserRole).where(UserRole.user_id == user_id).options(selectinload(UserRole.role))
        )
        return result.scalars().all()

    async def update_failed_login(self, user_id, failed_count, locked_until=None):
        user = await self.get_by_id(user_id)
        if user:
            user.failed_login_count = failed_count
            user.locked_until = locked_until
            await self.db.flush()

    async def update_successful_login(self, user_id, ip, user_agent):
        user = await self.get_by_id(user_id)
        if user:
            user.failed_login_count = 0
            user.locked_until = None
            user.last_login_at = datetime.now(timezone.utc)
            user.last_login_ip = ip
            await self.db.flush()

    async def save_mfa_setup(self, user_id, totp_secret, backup_codes):
        user = await self.get_by_id(user_id)
        if user:
            user.mfa_secret = totp_secret
            user.mfa_backup_codes = {"codes": backup_codes}
            await self.db.flush()

    async def activate_mfa(self, user_id):
        user = await self.get_by_id(user_id)
        if user:
            user.mfa_enabled = True
            await self.db.flush()

    async def get_active_sessions(self, user_id):
        from app.models.models import UserSession
        result = await self.db.execute(
            select(UserSession).where(
                UserSession.user_id == user_id,
                UserSession.revoked_at.is_(None)
            )
        )
        return result.scalars().all()

    async def revoke_session(self, user_id, session_id, redis):
        from app.models.models import UserSession
        result = await self.db.execute(
            select(UserSession).where(UserSession.id == UUID(session_id), UserSession.user_id == user_id)
        )
        session = result.scalar_one_or_none()
        if session:
            session.revoked_at = datetime.now(timezone.utc)
            await self.db.flush()

    async def revoke_all_sessions(self, user_id):
        from app.models.models import UserSession
        result = await self.db.execute(
            select(UserSession).where(UserSession.user_id == UUID(str(user_id)), UserSession.revoked_at.is_(None))
        )
        for session in result.scalars().all():
            session.revoked_at = datetime.now(timezone.utc)
        await self.db.flush()
