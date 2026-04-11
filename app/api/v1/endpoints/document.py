from app.domain.schemas.document import DocumentTreeResponseSchema
from app.core.exceptions import CustomExceptionCode
from api_exception import APIException
from app.domain.schemas.document import DocumentDataSchema
from app.infrastructure.db.session import DbSession
from app.infrastructure.clients.pageindex_client import PageIndexClient
from app.infrastructure.repositories.document_repo import DocumentRepository
import aiofiles
import os
from fastapi import APIRouter, File
from api_exception import APIResponse
from app.domain.schemas.document import DocumentRequestSchema
from app.domain.schemas.document import DocumentResponseSchema
from typing import Any, cast

router = APIRouter()


@router.post("", response_model=DocumentResponseSchema, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
async def create_document(
    db: DbSession,
    file: DocumentRequestSchema = File(...),
) -> DocumentResponseSchema:
    filename = file.document.filename or "uploaded_document"
    os.makedirs("./docs", exist_ok=True)
    file_path = f"./docs/{filename}"

    async with aiofiles.open(file_path, "wb") as out_file:
        content = await file.document.read()
        await out_file.write(content)

    page_index_client = PageIndexClient()
    doc_id = page_index_client.upload_document(file_path=file_path)

    document_repo = DocumentRepository(db)
    await document_repo.create_document(filename=filename, document_id=doc_id)

    return DocumentResponseSchema(data=DocumentDataSchema(document_id=doc_id))

@router.get('/{document_id}/tree',response_model=DocumentTreeResponseSchema, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
async def get_document_tree(document_id: str) -> DocumentTreeResponseSchema:
    page_index_client = PageIndexClient()
    try:
        tree = await page_index_client.poll_document_tree(doc_id=document_id)
    except Exception as e:
        raise APIException(
            error_code=CustomExceptionCode.DOCUMENT_PROCESSING_ERROR,
            message=f"Error occurred while processing document tree: {e}"
        ) from e
    return DocumentTreeResponseSchema(data=tree)