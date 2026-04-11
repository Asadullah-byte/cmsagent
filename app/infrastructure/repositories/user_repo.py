from sqlalchemy import select

from app.infrastructure.db.session import DbSession
from app.domain.models import UsersModel


class UserRespository:
    def __init__(self, db: DbSession):
        self.db = db

    async def get_user_by_id(self, user_id):
        stmt = select(UsersModel).where(UsersModel.id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_by_email(self, email):
        stmt = select(UsersModel).where(UsersModel.email == email)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(self, user_data):
        new_user = UsersModel(**user_data)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return new_user