from sqlalchemy import select
import uuid

from app.infrastructure.db.session import DbSession
from app.domain.models import UsersModel


class UserRepository:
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

    async def get_or_create_user(self, email: str, name: str | None = None):
        existing_user = await self.get_user_by_email(email)
        if existing_user is not None:
            if name and existing_user.name != name:
                existing_user.name = name
                await self.db.commit()
                await self.db.refresh(existing_user)
            return existing_user

        new_user = UsersModel(
            id=uuid.uuid4(),
            email=email,
            name=name or "Unknown",
        )
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return new_user

    async def create_user(self, user_data):
        new_user = UsersModel(**user_data)
        self.db.add(new_user)
        await self.db.commit()
        await self.db.refresh(new_user)
        return new_user