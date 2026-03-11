"""app/db/redis.py — Redis async client"""
from redis.asyncio import ConnectionPool, Redis
from app.core.config import settings

_pool: ConnectionPool = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool.from_url(
            str(settings.REDIS_URL),
            max_connections=50,
            decode_responses=False,
        )
    return _pool


async def get_redis() -> Redis:
    return Redis(connection_pool=get_pool())
