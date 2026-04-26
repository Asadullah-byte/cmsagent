from sqlalchemy import ForeignKey
from tensorflow.python.ops.functional_ops import For
from datetime import datetime

import uuid
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import UUID

from app.infrastructure.db.session import Base


class TicketModel(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[int] = mapped_column(
        nullable=False, unique=True, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(), ForeignKey(
        "users.id", ondelete="CASCADE",   onupdate="CASCADE"), nullable=False, index=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(
        timezone=True), nullable=False, default=datetime.now, onupdate=datetime.now)
