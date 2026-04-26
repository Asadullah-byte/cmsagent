from sqlalchemy import ForeignKey
from app.domain.enums.payment_types import PaymentTypesEnum
from datetime import datetime
from sqlalchemy import DateTime, Enum
from sqlalchemy import UUID
import uuid
from sqlalchemy.orm import Mapped, mapped_column
from app.infrastructure.db.session import Base


class OrdersModel(Base):
    __tablename__ = "orders"
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(), ForeignKey("users.id", onupdate="CASCADE", ondelete="CASCADE"), nullable=False, index=True)
    item_name: Mapped[str] = mapped_column(nullable=False, index=True)
    quantity: Mapped[int]
    price: Mapped[float]
    placed_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False)
    payment_type: Mapped[PaymentTypesEnum] = mapped_column(
        Enum(PaymentTypesEnum, name="payment_types_enum", values_callable = lambda enum: [e.value for e in enum],native_enum=True), nullable=False, index=True)
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now)
    updated_at: Mapped[DateTime] = mapped_column(DateTime(
        timezone=True), nullable=False, default=datetime.now, onupdate=datetime.now)
