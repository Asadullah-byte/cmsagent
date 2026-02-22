from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from redis.asyncio import ConnectionPool
from app.core.config import settings
from redis.asyncio import Redis

_redis: Redis | None = None


async def get_redis_client() -> Redis:
    try:
        global _redis
        if _redis is None:
            conntection_pool = ConnectionPool.from_url(
                settings.REDIS_URL, decode_responses=True
            )
            _redis = Redis.from_pool(conntection_pool)
        return _redis
    except Exception as e:
        raise APIException(
            error_code=CustomExceptionCode.REDIS_CONNECTION_ERROR,
            http_status_code=500,
            message=f"Failed to connect to Redis: {e}",
        ) from e