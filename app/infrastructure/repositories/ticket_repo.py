import uuid
from sqlalchemy import select

from app.domain.models.ticket import TicketModel
from app.infrastructure.db.session import DbSession


class TicketRepository:
    def __init__(self, db: DbSession):
        self.db = db

    async def get_ticket_by_ticket_id(self, ticket_id: int):
        stmt = select(TicketModel).where(TicketModel.ticket_id == ticket_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_ticket(self, ticket_id: int, user_id: uuid.UUID):
        existing_ticket = await self.get_ticket_by_ticket_id(ticket_id)
        if existing_ticket is not None:
            return existing_ticket

        new_ticket = TicketModel(ticket_id=ticket_id, user_id=user_id)
        self.db.add(new_ticket)
        await self.db.commit()
        await self.db.refresh(new_ticket)
        return new_ticket