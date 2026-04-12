from api_exception import ResponseModel
from pydantic import BaseModel
from pydantic import Field


class DocumentDataSchema(BaseModel):
    document_id: str = Field(...,
                             description="The unique identifier for the uploaded document")


class DocumentResponseSchema(ResponseModel):
    data: DocumentDataSchema | None = Field(
        None, description="Data related to the document response")


class DocumentTreeResponseSchema(ResponseModel):
    data: dict | None = Field(
        None, description="The hierarchical tree structure of the document")
