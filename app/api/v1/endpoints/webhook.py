from api_exception import APIResponse
from typing import Any
from typing import cast
from app.domain.schemas.ticket import TicketWebhookResponseSchema
from app.domain.schemas.ticket import TicketWebhookDataSchema
from fastapi import APIRouter, BackgroundTasks, Body

from app.core.logger import log
from app.domain.schemas.ticket import TicketWebhookRequestSchema
from app.infrastructure.services.ticket_workflow import process_ticket_workflow


router = APIRouter()

_agent_manager = None


def set_agent_manager(manager):
    global _agent_manager
    _agent_manager = manager


async def process_ticket_event(ticket_id: int, user_email: str, user_name: str) -> None:
    await process_ticket_workflow(ticket_id=ticket_id, user_email=user_email, user_name=user_name, agent_manager=_agent_manager)


@router.post("", response_model=TicketWebhookResponseSchema, responses=cast(dict[int | str, dict[str, Any]], APIResponse.default()))
async def receive_ticket_webhook(
    background_tasks: BackgroundTasks,
    payload: TicketWebhookRequestSchema = Body(...),
) -> TicketWebhookResponseSchema:
    background_tasks.add_task(process_ticket_event,
                              payload.ticket_id, payload.user_email, payload.user_name)
    log.info("Webhook accepted", ticket_id=payload.ticket_id)
    return TicketWebhookResponseSchema(data=TicketWebhookDataSchema(ticket_id=payload.ticket_id))
