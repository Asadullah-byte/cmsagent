from app.infrastructure.agents.manager import AgentManager
from typing import Optional
from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from app.infrastructure.cache.client import get_redis_client
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.core.logger import log
from app.core.config import settings

agent_manager: Optional[AgentManager] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        log.info("Starting application...", project=settings.PROJECT_NAME)
        redis = await get_redis_client()


        agent_manager = AgentManager()
        await agent_manager.initialize_agent()
        from app.api.v1.endpoints import agents as agent_route
        from app.api.v1.endpoints import webhook as webhook_route
        log.info("Agent manager initialized successfully")

        agent_route.set_agent_manager(agent_manager)
        webhook_route.set_agent_manager(agent_manager)
        yield

        log.info("Shutting down application...", project=settings.PROJECT_NAME)

        await redis.close()
        await agent_manager.cleanup()
    except Exception as e:
        raise APIException(
            error_code=CustomExceptionCode.LIFESPAN_INIT_ERROR, http_status_code=500
        ) from e
    finally:
        log.info("Application shutdown complete",
                 project=settings.PROJECT_NAME)
