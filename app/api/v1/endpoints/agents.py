from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from fastapi import Body
from app.domain.schemas.agent import AgentRequestSchema
from app.domain.schemas.agent import AgentResponseSchema
from app.core.logger import log
from fastapi import APIRouter
from fastapi import HTTPException


router = APIRouter()

_agent_manager = None


def set_agent_manager(manager):
    global _agent_manager
    _agent_manager = manager


@router.get("/list")
async def list_agents():
    if _agent_manager is None:
        raise HTTPException(
            status_code=500, detail="Agent manager not initialized")
    return {"agents": list(_agent_manager.agents.keys())}


@router.post("/run", response_model=AgentResponseSchema)
async def chat_with_agent(request: AgentRequestSchema = Body(...)) -> AgentResponseSchema:
    if _agent_manager is None:
        raise HTTPException(
            status_code=500, detail="Agent manager not initialized")
    log.debug(f"agent manager: {_agent_manager}")
    try:
        result = await _agent_manager.run_agent(request.message, request.context, request.session_id)
        return result
    except Exception as e:
        log.error(f"Error running agent: {e}")
        raise APIException(error_code=CustomExceptionCode.SIMULATED_ERROR, message=str(e))
