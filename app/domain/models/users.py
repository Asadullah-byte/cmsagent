from datetime import datetime
from sqlalchemy import DateTime
from sqlalchemy.types import UUID
import uuid
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import Mapped
from app.infrastructure.db.session import Base


class UsersModel(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(nullable=False)
    email: Mapped[str] = mapped_column(nullable=False, unique=True, index=True)
    password: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now())
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now())
    last_signin_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=True)
