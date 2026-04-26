from __future__ import annotations
import re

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
from app.infrastructure.repositories.user_repo import UserRepository


FALLBACK_REPLY_TEXT = "Thanks for contacting support. We received your ticket and will follow up soon."
ACTIONABLE_INTENTS = {"replacement", "refund", "cancellation"}
ZENDESK_STATUS_MAP = {
    "pending": "pending",
    "in_progress": "open",
    "open": "open",
    "new": "new",
    "solved": "solved",
}
ORDER_ID_PATTERN = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}\b"
)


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


def _ensure_agent_name(text: str) -> str:
    return text.replace("[your name]", "Robert").replace("[Your Name]", "Robert")


def _extract_first_json_block(text: str) -> dict[str, Any] | None:
    if not text.strip():
        return None

    candidates = [text.strip()]
    fenced = re.search(r"```json\s*(\{.*?\})\s*```", text, flags=re.DOTALL)
    if fenced:
        candidates.insert(0, fenced.group(1).strip())

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            continue
    return None


def _extract_order_id_from_text(*chunks: str | None) -> str | None:
    combined = "\n".join(chunk for chunk in chunks if isinstance(chunk, str))
    match = ORDER_ID_PATTERN.search(combined)
    return match.group(0) if match else None


def _infer_request_intent(*chunks: str | None) -> str:
    text = " ".join(chunk.lower() for chunk in chunks if isinstance(chunk, str))
    if any(keyword in text for keyword in ("replace", "replacement", "exchange")):
        return "replacement"
    if any(keyword in text for keyword in ("refund", "money back", "chargeback")):
        return "refund"
    if any(keyword in text for keyword in ("cancel", "cancelation", "cancellation")):
        return "cancellation"
    return "other"


def _normalize_agent_status(status: str | None) -> str | None:
    if not status:
        return None
    normalized = status.strip().lower()
    return ZENDESK_STATUS_MAP.get(normalized)


def _derive_ticket_status(intent: str, order_id: str | None, agent_status: str | None) -> str | None:
    if intent in ACTIONABLE_INTENTS:
        if order_id:
            return ZENDESK_STATUS_MAP["pending"]
        return ZENDESK_STATUS_MAP["in_progress"]

    return _normalize_agent_status(agent_status)


def _extract_latest_comment_body(
    comments: list[dict[str, Any]],
    requester_id: int | None,
) -> str | None:
    # Prefer the latest public requester comment; fall back to the latest public comment.
    for comment in reversed(comments):
        if not isinstance(comment, dict):
            continue
        body = comment.get("plain_body") or comment.get("body")
        if not isinstance(body, str) or not body.strip():
            continue

        is_public = comment.get("public") is True
        author_id = comment.get("author_id")

        if requester_id is not None and is_public and author_id == requester_id:
            return body.strip()

    for comment in reversed(comments):
        if not isinstance(comment, dict):
            continue
        body = comment.get("plain_body") or comment.get("body")
        if isinstance(body, str) and body.strip() and comment.get("public") is True:
            return body.strip()

    return None


def _build_agent_prompt(
    ticket: dict[str, Any],
    requester_email: str | None,
    document_tree: dict[str, Any] | None,
    hinted_order_id: str | None,
    latest_comment: str | None,
) -> str:
    subject = ticket.get("subject") or "No subject"
    description = ticket.get("description") or "No description provided"
    newest_comment = latest_comment or "No latest comment available."
    requester = requester_email or "unknown"
    document_context = "No uploaded document context is available."

    if document_tree:
        serialized_tree = json.dumps(document_tree, ensure_ascii=True)
        document_context = (
            "Use this uploaded document tree to ground your answer when relevant:\n"
            f"{serialized_tree[:6000]}"
        )

    return (
        "You are a support assistant. Draft a clear, concise, empathetic reply for this Zendesk ticket.\n"
        "When needed, call tools to fetch user orders and evaluate policy eligibility before answering.\n\n"
        "Company policy windows to reason with:\n"
        "- Cancellation: allowed within 24 hours of order placement.\n"
        "- Replacement: allowed within 7 days of order placement.\n"
        "- Refund: allowed within 14 days of order placement.\n"
        "If data is missing or ambiguous, explain what is needed next.\n\n"
        f"Requester email: {requester}\n"
        f"Hinted order_id extracted from ticket text: {hinted_order_id or 'none'}\n"
        f"Subject: {subject}\n"
        f"Initial description:\n{description}\n\n"
        f"Latest ticket comment (highest priority for intent):\n{newest_comment}\n\n"
        f"{document_context}\n\n"
        "Return JSON only with this exact schema:\n"
        "{\n"
        "  \"message\": \"string\",\n"
        "  \"intent\": \"replacement|refund|cancellation|other\",\n"
        "  \"status\": \"in_progress|pending|unchanged\",\n"
        "  \"order_id\": \"uuid-or-null\",\n"
        "  \"reason\": \"short explanation\"\n"
        "}"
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


async def process_ticket_workflow(ticket_id: int, user_email: str, user_name:str,agent_manager: Any | None) -> None:
    try:
        latest_document_id: str | None = None
        latest_document_tree: dict[str, Any] | None = None

        async with async_session() as session:
            user_repository = UserRepository(session)
            user = await user_repository.get_or_create_user(
                email=user_email,
                name=user_name,
            )
            ticket_repository = TicketRepository(session)
            await ticket_repository.create_ticket(ticket_id, user.id)

            document_repository = DocumentRepository(session)
            latest_document = await document_repository.get_latest_document()
            if latest_document is not None:
                latest_document_id = latest_document.document_id

        if latest_document_id is not None:
            try:
                page_index_client = PageIndexClient()
                tree = await page_index_client.poll_document_tree(doc_id=latest_document_id)
                latest_document_tree = tree if isinstance(tree, dict) else {
                    "data": tree}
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
        requester_id = ticket.get("requester_id") if isinstance(ticket.get("requester_id"), int) else None
        comments = await zendesk.get_ticket_comments(ticket_id)
        latest_comment = _extract_latest_comment_body(comments, requester_id)
        subject = ticket.get("subject") if isinstance(ticket.get("subject"), str) else ""
        description = ticket.get("description") if isinstance(ticket.get("description"), str) else ""
        extracted_order_id = _extract_order_id_from_text(latest_comment, subject, description)
        inferred_intent = _infer_request_intent(latest_comment, subject, description)

        requester_email: str | None = None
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
            desired_status = _derive_ticket_status(
                intent=inferred_intent,
                order_id=extracted_order_id,
                agent_status=None,
            )
        else:
            prompt = _build_agent_prompt(
                ticket,
                requester_email,
                latest_document_tree,
                hinted_order_id=extracted_order_id,
                latest_comment=latest_comment,
            )
            context = {
                "user_id": requester_email or f"zendesk-user-{requester_id or 'unknown'}",
                "source": "zendesk_webhook",
                "ticket_id": ticket_id,
                "document_id": latest_document_id,
                "document_tree": latest_document_tree,
                "user_email": requester_email or user_email,
                "user_name": user_name,
                "latest_comment": latest_comment,
                "order_id_hint": extracted_order_id,
                "intent_hint": inferred_intent,
            }
            try:
                agent_raw_output = await _generate_agent_reply_with_retry(
                    agent_manager=agent_manager,
                    prompt=prompt,
                    context=context,
                    session_id=f"zendesk-ticket-{ticket_id}",
                    ticket_id=ticket_id,
                )

                parsed = _extract_first_json_block(agent_raw_output)
                if parsed is None:
                    reply_text = _ensure_agent_name(agent_raw_output.strip() or FALLBACK_REPLY_TEXT)
                    desired_status = _derive_ticket_status(
                        intent=inferred_intent,
                        order_id=extracted_order_id,
                        agent_status=None,
                    )
                else:
                    message = parsed.get("message")
                    agent_intent = parsed.get("intent")
                    agent_status = parsed.get("status")
                    agent_order_id = parsed.get("order_id")

                    reply_text = _ensure_agent_name(
                        (
                        message.strip()
                        if isinstance(message, str) and message.strip()
                        else FALLBACK_REPLY_TEXT
                    )
                    )

                    normalized_intent = (
                        agent_intent.strip().lower()
                        if isinstance(agent_intent, str) and agent_intent.strip().lower() in ACTIONABLE_INTENTS.union({"other"})
                        else inferred_intent
                    )
                    normalized_order_id = (
                        agent_order_id.strip()
                        if isinstance(agent_order_id, str) and ORDER_ID_PATTERN.fullmatch(agent_order_id.strip())
                        else extracted_order_id
                    )

                    desired_status = _derive_ticket_status(
                        intent=normalized_intent,
                        order_id=normalized_order_id,
                        agent_status=agent_status if isinstance(agent_status, str) else None,
                    )
            except Exception as exc:
                log.error(
                    "Agent generation failed, using fallback response",
                    ticket_id=ticket_id,
                    error=str(exc),
                )
                reply_text = FALLBACK_REPLY_TEXT
                reply_text = _ensure_agent_name(reply_text)
                desired_status = _derive_ticket_status(
                    intent=inferred_intent,
                    order_id=extracted_order_id,
                    agent_status=None,
                )

        await zendesk.update_ticket(
            ticket_id=ticket_id,
            body=reply_text,
            status=desired_status,
        )
        log.info(
            "Ticket workflow completed",
            ticket_id=ticket_id,
            requester_email=requester_email,
            intent=inferred_intent,
            order_id=extracted_order_id,
            ticket_status=desired_status,
        )
    except httpx.HTTPStatusError as exc:
        response_text = exc.response.text[:
                                          500] if exc.response is not None else ""
        log.error(
            "Zendesk API request failed",
            ticket_id=ticket_id,
            status_code=exc.response.status_code if exc.response is not None else None,
            response_text=response_text,
            error=str(exc),
        )
    except ZendeskConfigurationError as exc:
        log.error("Zendesk configuration error",
                  ticket_id=ticket_id, error=str(exc))
    except Exception as exc:
        log.error("Ticket workflow failed",
                  ticket_id=ticket_id, error=str(exc))
