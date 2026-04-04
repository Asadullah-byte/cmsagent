from api_exception import ResponseModel
from typing import cast
from typing import Any
from api_exception import APIResponse
from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from app.core.cache import get_cache
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.db.session import get_db_session
from fastapi import Depends
from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.post('/register', response_model=ResponseModel, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
async def register(body: ):
    return {"message": "User registration endpoint - to be implemented"}

@router.get(
    "",
    response_model=ResponseModel,
    responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()),
)
async def root(
    name: str | None = None,
    redis_client=Depends(get_cache),
    db: AsyncSession = Depends(get_db_session),
):
    if not name:
        raise APIException(
            error_code=CustomExceptionCode.NAME_REQUIRED,
            http_status_code=422,
        )
    if name == "error":
        raise APIException(
            error_code=CustomExceptionCode.SIMULATED_ERROR,
            http_status_code=500,
        )
    last_visited_name = await redis_client.get("last_visited_name")
    if last_visited_name:
        return ResponseModel(
            message="Welcome back to the API",
            data={
                "project": settings.PROJECT_NAME,
                "name": name,
                "last_visited_name": last_visited_name.decode(),
            },
        )
    await redis_client.set("last_visited_name", name or "Guest", ex=30)

    return ResponseModel(
        message="Welcome to the API",
        data={
            "project": settings.PROJECT_NAME,
            "name": name or "Guest",
        },
    )
