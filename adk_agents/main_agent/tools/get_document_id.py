from app.infrastructure.db.session import async_session
from app.infrastructure.repositories.document_repo import DocumentRepository


async def get_document_id() -> dict[str, str] | None:
    async with async_session() as db:
        repository = DocumentRepository(db)
        document = await repository.get_latest_document()
        if document is None:
            return None

    return {"document_id": document.document_id, "filename": document.filename}