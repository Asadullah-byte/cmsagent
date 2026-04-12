from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.domain.models import OrdersModel
from uuid import UUID
from app.infrastructure.db.session import engine

async def get_order(order_id: UUID):
    async with AsyncSession(engine) as db:
        query = await db.execute(select(OrdersModel).where(OrdersModel.id == order_id))
        order = query.scalar_one_or_none()
        if order is None:
            return None
    return {"id": str(order.id), "item_name": order.item_name, "quantity": order.quantity, "price": order.price, "placed_at": order.placed_at, "payment_type": order.payment_type.value}
    