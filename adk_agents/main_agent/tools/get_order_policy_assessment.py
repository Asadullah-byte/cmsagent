from datetime import datetime, timedelta, timezone
from typing import cast
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models import OrdersModel
from app.infrastructure.db.session import engine


CANCEL_WINDOW_HOURS = 24
REPLACEMENT_WINDOW_DAYS = 7
REFUND_WINDOW_DAYS = 14


async def get_order_policy_assessment(order_id: str, request_type: str):
    try:
        normalized_order_id = UUID(order_id)
    except ValueError:
        return {"error": "Invalid order_id format. Expected UUID."}

    normalized_request_type = request_type.strip().lower()
    if normalized_request_type in {"cancelation", "cancellation"}:
        normalized_request_type = "cancellation"

    if normalized_request_type not in {"replacement", "refund", "cancellation"}:
        return {
            "error": "Unsupported request_type. Use replacement, refund, or cancellation."
        }

    async with AsyncSession(engine) as db:
        order_query = await db.execute(
            select(OrdersModel).where(OrdersModel.id == normalized_order_id)
        )
        order = order_query.scalar_one_or_none()

    if order is None:
        return {"order_id": str(normalized_order_id), "eligible": False, "reason": "Order not found."}

    placed_at = cast(datetime | None, order.placed_at)
    if placed_at is None:
        return {
            "order_id": str(order.id),
            "request_type": normalized_request_type,
            "eligible": False,
            "reason": "Order placement time is missing, manual review required.",
        }

    if placed_at.tzinfo is None:
        placed_at = placed_at.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    elapsed = now - placed_at

    if normalized_request_type == "cancellation":
        eligible = elapsed <= timedelta(hours=CANCEL_WINDOW_HOURS)
        policy = f"Cancellation allowed within {CANCEL_WINDOW_HOURS} hours of order placement."
    elif normalized_request_type == "replacement":
        eligible = elapsed <= timedelta(days=REPLACEMENT_WINDOW_DAYS)
        policy = f"Replacement allowed within {REPLACEMENT_WINDOW_DAYS} days of order placement."
    else:
        eligible = elapsed <= timedelta(days=REFUND_WINDOW_DAYS)
        policy = f"Refund allowed within {REFUND_WINDOW_DAYS} days of order placement."

    return {
        "order_id": str(order.id),
        "user_id": str(order.user_id),
        "request_type": normalized_request_type,
        "eligible": eligible,
        "policy": policy,
        "placed_at": placed_at.isoformat(),
        "age_days": elapsed.days,
        "order": {
            "item_name": order.item_name,
            "quantity": order.quantity,
            "price": order.price,
            "payment_type": order.payment_type.value,
        },
    }
