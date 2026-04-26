from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.domain.models import OrdersModel
from uuid import UUID
from app.infrastructure.db.session import engine
from datetime import datetime
from typing import cast

async def get_order(order_id: str):
    try:
        normalized_id = UUID(order_id)
    except ValueError:
        return {"error": "Invalid order_id format. Expected UUID."}

    async with AsyncSession(engine) as db:
        query = await db.execute(select(OrdersModel).where(OrdersModel.id == normalized_id))
        order = query.scalar_one_or_none()
        if order is None:
            return None

    placed_at = cast(datetime | None, order.placed_at)

    return {
        "id": str(order.id),
        "user_id": str(order.user_id),
        "item_name": order.item_name,
        "quantity": order.quantity,
        "price": order.price,
        "placed_at": placed_at.isoformat() if placed_at else None,
        "payment_type": order.payment_type.value,
    }
    