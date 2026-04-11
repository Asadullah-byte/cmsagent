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
        payload = {
            "ticket": {
                "comment": {
                    "body": body,
                    "public": True,
                }
            }
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.put(
                f"{self.base_url}/tickets/{ticket_id}.json",
                auth=self.auth,
                json=payload,
            )
            response.raise_for_status()
