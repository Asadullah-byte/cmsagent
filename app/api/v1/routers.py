from fastapi import APIRouter
from app.api.v1.endpoints import agents
from app.api.v1.endpoints import document
from app.api.v1.endpoints import webhook
api_router = APIRouter()
api_router.include_router(agents.router, prefix="/agents", tags=["agents"])
api_router.include_router(webhook.router, prefix="/webhook", tags=["webhook"])
api_router.include_router(document.router, prefix="/documents", tags=["documents"])