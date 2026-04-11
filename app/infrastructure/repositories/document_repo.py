from sqlalchemy import select

from app.domain.models.document import DocumentModel
from app.infrastructure.db.session import DbSession


class DocumentRepository:
    def __init__(self, db: DbSession):
        self.db = db

    async def create_document(self, filename: str, document_id: str) -> DocumentModel:
        existing_document = await self.get_document_by_document_id(document_id)
        if existing_document is not None:
            return existing_document

        document = DocumentModel(filename=filename, document_id=document_id)
        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)
        return document

    async def get_document_by_document_id(self, document_id: str) -> DocumentModel | None:
        stmt = select(DocumentModel).where(DocumentModel.document_id == document_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_document(self) -> DocumentModel | None:
        stmt = select(DocumentModel).order_by(DocumentModel.created_at.desc()).limit(1)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()