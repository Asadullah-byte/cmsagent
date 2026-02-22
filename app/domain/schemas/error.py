from typing import Optional
from pydantic import BaseModel


class APIError(BaseModel):
    code: str
    detail: Optional[str] = None
