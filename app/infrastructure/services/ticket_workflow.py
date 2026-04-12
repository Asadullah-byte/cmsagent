from __future__ import annotations

import asyncio
import json
from typing import Any
import httpx

from app.core.logger import log
from app.infrastructure.clients.pageindex_client import PageIndexClient
from app.infrastructure.clients.zendesk_client import ZendeskClient
from app.infrastructure.clients.zendesk_client import ZendeskConfigurationError
from app.infrastructure.db.session import async_session
from app.infrastructure.repositories.document_repo import DocumentRepository
from app.infrastructure.repositories.ticket_repo import TicketRepository


FALLBACK_REPLY_TEXT = "Thanks for contacting support. We received your ticket and will follow up soon."


def _is_transient_agent_error(exc: Exception) -> bool:
    message = str(exc).lower()
    markers = (
        "503",
        "unavailable",
        "high demand",
        "deadline exceeded",
        "timeout",
        "resource exhausted",
    )
    return any(marker in message for marker in markers)


def _extract_agent_message(agent_result: dict[str, Any]) -> str:
    data = agent_result.get("data")
    if isinstance(data, dict):
        message = data.get("message")
        if isinstance(message, str) and message.strip():
            return message.strip()

    fallback = agent_result.get("message")
    if isinstance(fallback, str) and fallback.strip():
        return fallback.strip()

    return "Thanks for reaching out. We received your ticket and will get back shortly."


def _build_agent_prompt(
    ticket: dict[str, Any],
    requester_email: str | None,
    document_tree: dict[str, Any] | None,
) -> str:
    subject = ticket.get("subject") or "No subject"
    description = ticket.get("description") or "No description provided"
    requester = requester_email or "unknown"
    document_context = "No uploaded document context is available."

    if document_tree:
        serialized_tree = json.dumps(document_tree, ensure_ascii=True)
        document_context = (
            "Use this uploaded document tree to ground your answer when relevant:\n"
            f"{serialized_tree[:6000]}"
        )

    return (
        "You are a support assistant. Draft a clear, concise, empathetic reply for this Zendesk ticket.\n\n"
        f"Requester email: {requester}\n"
        f"Subject: {subject}\n"
        f"Description:\n{description}\n\n"
        f"{document_context}\n\n"
        "Return only the message body to send to the user."
    )


async def _generate_agent_reply_with_retry(
    agent_manager: Any,
    prompt: str,
    context: dict[str, Any],
    session_id: str,
    ticket_id: int,
) -> str:
    retry_delays = [1, 2, 4]
    max_attempts = len(retry_delays) + 1

    for attempt in range(1, max_attempts + 1):
        try:
            agent_result = await agent_manager.run_agent(
                message=prompt,
                context=context,
                session_id=session_id,
            )
            return _extract_agent_message(agent_result)
        except Exception as exc:
            if not _is_transient_agent_error(exc) or attempt == max_attempts:
                raise

            delay_seconds = retry_delays[attempt - 1]
            log.warning(
                "Agent generation transient failure, retrying",
                ticket_id=ticket_id,
                attempt=attempt,
                max_attempts=max_attempts,
                delay_seconds=delay_seconds,
                error=str(exc),
            )
            await asyncio.sleep(delay_seconds)

    return FALLBACK_REPLY_TEXT


async def process_ticket_workflow(ticket_id: int, agent_manager: Any | None) -> None:
    try:
        latest_document_id: str | None = None
        latest_document_tree: dict[str, Any] | None = None

        async with async_session() as session:
            repository = TicketRepository(session)
            await repository.create_ticket(ticket_id)

            document_repository = DocumentRepository(session)
            latest_document = await document_repository.get_latest_document()
            if latest_document is not None:
                latest_document_id = latest_document.document_id

        if latest_document_id is not None:
            try:
                page_index_client = PageIndexClient()
                tree = await page_index_client.poll_document_tree(doc_id=latest_document_id)
                latest_document_tree = tree if isinstance(tree, dict) else {"data": tree}
            except Exception as exc:
                log.warning(
                    "Could not fetch latest document tree for ticket workflow",
                    ticket_id=ticket_id,
                    document_id=latest_document_id,
                    error=str(exc),
                )

        zendesk = ZendeskClient()
        current_user = await zendesk.get_current_user()
        current_role = current_user.get("role")
        if current_role not in {"agent", "admin"}:
            current_email = current_user.get("email")
            raise ZendeskConfigurationError(
                "Zendesk credentials authenticated as a non-agent user "
                f"(role={current_role}, email={current_email}). Use an agent/admin "
                "email with API token."
            )

        ticket = await zendesk.get_ticket(ticket_id)

        requester_email: str | None = None
        requester_id = ticket.get("requester_id")
        if isinstance(requester_id, int):
            user = await zendesk.get_user(requester_id)
            email = user.get("email")
            requester_email = email if isinstance(email, str) else None

        if agent_manager is None:
            log.warning(
                "Agent manager unavailable, posting fallback response",
                ticket_id=ticket_id,
            )
            reply_text = FALLBACK_REPLY_TEXT
        else:
            prompt = _build_agent_prompt(ticket, requester_email, latest_document_tree)
            context = {
                "user_id": requester_email or f"zendesk-user-{requester_id or 'unknown'}",
                "source": "zendesk_webhook",
                "ticket_id": ticket_id,
                "document_id": latest_document_id,
                "document_tree": latest_document_tree,
            }
            try:
                reply_text = await _generate_agent_reply_with_retry(
                    agent_manager=agent_manager,
                    prompt=prompt,
                    context=context,
                    session_id=f"zendesk-ticket-{ticket_id}",
                    ticket_id=ticket_id,
                )
            except Exception as exc:
                log.error(
                    "Agent generation failed, using fallback response",
                    ticket_id=ticket_id,
                    error=str(exc),
                )
                reply_text = FALLBACK_REPLY_TEXT

        await zendesk.post_public_reply(ticket_id, reply_text)
        log.info(
            "Ticket workflow completed",
            ticket_id=ticket_id,
            requester_email=requester_email,
        )
    except httpx.HTTPStatusError as exc:
        response_text = exc.response.text[:500] if exc.response is not None else ""
        log.error(
            "Zendesk API request failed",
            ticket_id=ticket_id,
            status_code=exc.response.status_code if exc.response is not None else None,
            response_text=response_text,
            error=str(exc),
        )
    except ZendeskConfigurationError as exc:
        log.error("Zendesk configuration error", ticket_id=ticket_id, error=str(exc))
    except Exception as exc:
        log.error("Ticket workflow failed", ticket_id=ticket_id, error=str(exc))
