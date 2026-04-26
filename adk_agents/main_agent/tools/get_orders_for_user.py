from datetime import datetime, timezone
from typing import cast

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import OrdersModel, UsersModel
from app.infrastructure.db.session import engine


async def get_orders_for_user(user_email: str, limit: int = 5):
    normalized_email = user_email.strip().lower()
    if not normalized_email:
        return {"error": "user_email is required."}

    safe_limit = max(1, min(limit, 20))

    async with AsyncSession(engine) as db:
        user_query = await db.execute(
            select(UsersModel).where(UsersModel.email == normalized_email)
        )
        user = user_query.scalar_one_or_none()
        if user is None:
            return {
                "user_email": normalized_email,
                "orders": [],
                "message": "No user found for this email.",
            }

        orders_query = await db.execute(
            select(OrdersModel)
            .where(OrdersModel.user_id == user.id)
            .order_by(OrdersModel.placed_at.desc())
            .limit(safe_limit)
        )
        orders = orders_query.scalars().all()

    now = datetime.now(timezone.utc)
    serialized_orders = []
    for order in orders:
        placed_at = cast(datetime | None, order.placed_at)
        if placed_at is not None and placed_at.tzinfo is None:
            placed_at = placed_at.replace(tzinfo=timezone.utc)
        age_days = (now - placed_at).days if placed_at is not None else None
        serialized_orders.append(
            {
                "order_id": str(order.id),
                "item_name": order.item_name,
                "quantity": order.quantity,
                "price": order.price,
                "payment_type": order.payment_type.value,
                "placed_at": placed_at.isoformat() if placed_at else None,
                "age_days": age_days,
            }
        )

    return {
        "user_email": normalized_email,
        "user_id": str(user.id),
        "orders": serialized_orders,
    }
