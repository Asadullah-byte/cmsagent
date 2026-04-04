from api_exception import ResponseModel
from typing import Optional
from typing import Dict
from typing import Any
from pydantic import Field
from pydantic import BaseModel
class AgentRequestSchema(BaseModel):
    message:str = Field(..., description="The message to send to the agent")
    context: Dict[str, Any] = Field(default_factory=dict, description="The context to pass to the agent")
    session_id: Optional[str] = Field(None, description="The session ID for the conversation")
 
class AgentResponseSchema(ResponseModel):
    message: str = Field(..., description="The response message from the agent")
    session_id: Optional[str] = Field(
        None, description="The session ID for the conversation")
