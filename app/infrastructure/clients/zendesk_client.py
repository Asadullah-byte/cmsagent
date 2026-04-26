from __future__ import annotations
from typing import Any
import httpx
from app.core.config import settings


class ZendeskConfigurationError(RuntimeError):
    pass


class ZendeskClient:
    def __init__(self) -> None:
        if (
            not settings.ZENDESK_SUBDOMAIN
            or not settings.ZENDESK_EMAIL
            or not settings.ZENDESK_API_TOKEN
        ):
            raise ZendeskConfigurationError(
                "Zendesk credentials are missing. Set ZENDESK_SUBDOMAIN, "
                "ZENDESK_EMAIL, and ZENDESK_API_TOKEN."
            )

        self.base_url = f"https://{settings.ZENDESK_SUBDOMAIN}.zendesk.com/api/v2"
        self.auth = (f"{settings.ZENDESK_EMAIL}/token", settings.ZENDESK_API_TOKEN)
        self.timeout = settings.ZENDESK_TIMEOUT_SECONDS

    async def get_ticket(self, ticket_id: int) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/tickets/{ticket_id}.json",
                auth=self.auth,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("ticket", {})

    async def get_ticket_comments(self, ticket_id: int) -> list[dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/tickets/{ticket_id}/comments.json",
                auth=self.auth,
            )
            response.raise_for_status()
            data = response.json()
            comments = data.get("comments", [])
            return comments if isinstance(comments, list) else []

    async def get_current_user(self) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/users/me.json",
                auth=self.auth,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("user", {})

    async def get_user(self, user_id: int) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(
                f"{self.base_url}/users/{user_id}.json",
                auth=self.auth,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("user", {})

    async def post_public_reply(self, ticket_id: int, body: str) -> None:
        await self.update_ticket(ticket_id=ticket_id, body=body, status=None)

    async def update_ticket(self, ticket_id: int, body: str | None = None, status: str | None = None) -> None:
        ticket_payload: dict[str, Any] = {}
        if body is not None:
            ticket_payload["comment"] = {
                "body": body,
                "public": True,
            }
        if status is not None:
            ticket_payload["status"] = status

        if not ticket_payload:
            return

        payload = {
            "ticket": ticket_payload
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.put(
                f"{self.base_url}/tickets/{ticket_id}.json",
                auth=self.auth,
                json=payload,
            )
            response.raise_for_status()
