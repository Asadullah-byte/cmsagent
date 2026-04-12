from app.domain.schemas.agent import AgentResponseSchema
from google.genai import types
import uuid
from typing import Optional
from app.core.config import settings
from google.adk import Runner
from google.adk.artifacts.in_memory_artifact_service import InMemoryArtifactService
from google.adk.sessions import InMemorySessionService
import importlib
from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from pathlib import Path
import sys
from typing import Any, Dict
from app.core.logger import log


class AgentManager:
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.session_service = InMemorySessionService()
        self.artifact_service = InMemoryArtifactService()
        self.runner: Runner | None = None

    async def initialize_agent(self):
        try:
            adk_agents = Path(
                __file__).parent.parent.parent.parent / "adk_agents"
            sys.path.insert(0, str(adk_agents))

            discovered_agents = self._discover_agents(adk_agents)
            log.info(
                f"Discovered {len(discovered_agents)} agents: {discovered_agents}")

            # Load each discovered agent
            for agent_name in discovered_agents:
                await self._load_adk_agent(agent_name)

            if not self.agents:
                raise APIException(
                    error_code=CustomExceptionCode.DIRECTORY_NOT_FOUND,
                    http_status_code=404,
                    message="No ADK agents found to initialize",
                )

            default_agent = list(self.agents.values())[0]
            self.runner = Runner(
                agent=default_agent,
                session_service=self.session_service,
                artifact_service=self.artifact_service,
                app_name=settings.PROJECT_NAME,
            )

            log.info("Agent manager initialized successfully")
            log.info(
                f"Loaded {len(self.agents)} ADK agents: {list(self.agents.keys())}")

        except Exception as e:
            log.error(f"Error initializing AgentManager: {e}")
            raise APIException(
                error_code=CustomExceptionCode.AGENT_MANAGER_INIT_ERROR,
                http_status_code=500,
                message=f"Failed to initialize AgentManager: {e}",
            ) from e

    def _discover_agents(self, adk_agents_path: Path):
        agents = []

        if not adk_agents_path.exists() or not adk_agents_path.is_dir():
            log.warn(f"ADK agents directory not found at {adk_agents_path}")
            raise APIException(
                error_code=CustomExceptionCode.DIRECTORY_NOT_FOUND,
                http_status_code=404,
                message=f"ADK agents directory not found at {adk_agents_path}",
            )
        for item in adk_agents_path.iterdir():
            if not item.is_dir() or item.name.startswith("__") or item.name.startswith("."):
                continue

            agent_file = item / "agent.py"
            if not agent_file.exists():
                log.debug(f"No agent.py found in {item}, skipping")
                continue
            try:
                content = agent_file.read_text()
                if 'root_agent' in content:
                    agents.append(item.name)
                    log.debug(f'Disovered agent: {item.name}')
                else:
                    log.debug(
                        f"Skipping {item.name}: no root_aagent variable found!")
            except Exception as e:
                log.warning(f"Error checking {item.name}: {e}")
        return sorted(agents)

    async def _load_adk_agent(self, agent_name: str):
        try:
            module_path = f"{agent_name}.agent"
            agent_module = importlib.import_module(module_path)
            if not hasattr(agent_module, 'root_agent'):
                raise AttributeError(
                    f"Agent module {agent_name} missing 'root_agent'")

            root_agent = agent_module.root_agent
            self.agents[agent_name] = root_agent
            log.info(f"Loaded ADK agent: {agent_name}")

        except Exception as e:
            log.error(f"Failed to load agent {agent_name}: {str(e)}")
            raise

    async def cleanup(self):
        self.session_service._delete_session_impl(app_name=settings.PROJECT_NAME, user_id="default_user", session_id="")
        log.info("Agent manager cleaned up")

    async def run_agent(self, message: str, context: Dict[str, Any], session_id: Optional[str] = None) -> Dict[str, Any]:
        log.debug("inside the run_agent func")
        user_id = context.get("user_id", "default_user")

        if not self.runner:
            raise APIException(
                error_code=CustomExceptionCode.AGENT_MANAGER_INIT_ERROR,
                http_status_code=500,
                message="Agent runner not initialized",
            )

        if not session_id:
            session_id = str(uuid.uuid4())

        session = await self.session_service.get_session(
            app_name=settings.PROJECT_NAME, session_id=session_id, user_id=user_id)
        if not session:
            session = await self.session_service.create_session(
                app_name=settings.PROJECT_NAME, session_id=session_id, user_id=user_id)
        request_content = types.Content(
            role="user", parts=[types.Part(text=message)])
        log.debug(f"request content: {request_content}")
        events = self.runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=request_content,
        )
        log.info(f"events: {events}")
        raw_events = []
        async for event in events:
            raw_events.append(event.model_dump(exclude_none=True))
            log.debug(f"event: {event}")
            if hasattr(event, 'content') and event.is_final_response() and event.content and event.content.role == "model":

                if not event.content.parts:
                    raise APIException(
                        error_code=CustomExceptionCode.AGENT_RESPONSE_ERROR,
                        http_status_code=500,
                        message="Agent response is empty",
                    )
                final_response = event.content.parts[0].text
                log.debug(f"Final response from agent: {final_response}")
                return AgentResponseSchema(message="Agent response generated", data={"message": final_response or "", "session_id": session_id}, session_id=session_id).model_dump()
        return AgentResponseSchema(message="Agent response not generated", data=None, session_id=session_id).model_dump()
