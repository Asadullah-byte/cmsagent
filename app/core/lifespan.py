from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from app.infrastructure.cache.client import get_redis_client
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.logger import log
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        log.info("Starting application...", project=settings.PROJECT_NAME)
        redis = await get_redis_client()
        yield
        await redis.close()
        log.info("Shutting down application...", project=settings.PROJECT_NAME)
    except Exception as e:
        raise APIException(
            error_code=CustomExceptionCode.LIFESPAN_INIT_ERROR, http_status_code=500
        ) from e
    finally:
        log.info("Application shutdown complete", project=settings.PROJECT_NAME)
