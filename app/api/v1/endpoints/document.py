from fastapi import UploadFile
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
from app.domain.schemas.document import DocumentResponseSchema
from typing import Any, cast

router = APIRouter()


@router.post("", response_model=DocumentResponseSchema, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
async def create_document(
    db: DbSession,
    file: UploadFile = File(...,
                            description="The document file to be uploaded")
) -> DocumentResponseSchema:
    filename = file.filename or "uploaded_document"
    os.makedirs("./docs", exist_ok=True)
    file_path = f"./docs/{filename}"
    MAX_SIZE = 50 * 1024 * 1024
    content = await file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise APIException(
            error_code=CustomExceptionCode.FILE_TOO_LARGE,
            message=f"File size exceeds the maximum limit of {MAX_SIZE} bytes"
        )
    async with aiofiles.open(file_path, "wb") as out_file:
        while chunk := await file.read(10 * 1024 * 1024):
            await out_file.write(chunk)

    page_index_client = PageIndexClient()
    doc_id =await  page_index_client.upload_document(file_path=file_path)

    document_repo = DocumentRepository(db)
    await document_repo.create_document(filename=filename, document_id=doc_id)

    return DocumentResponseSchema(data=DocumentDataSchema(document_id=doc_id))


@router.get('/{document_id}/tree', response_model=DocumentTreeResponseSchema, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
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
