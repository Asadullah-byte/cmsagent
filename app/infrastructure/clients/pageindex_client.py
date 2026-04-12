import asyncio
import time

from app.core.config import settings
from pageindex import PageIndexClient as PageIndexSDKClient


class PageIndexConfigurationError(RuntimeError):
    pass


class PageIndexClient:
    async def __init__(self) -> None:
        if not settings.PAGEINDEX_API_KEY:
            raise PageIndexConfigurationError(
                "PageIndex API key is missing. Set PAGEINDEX_API_KEY.")
        self.api_key = settings.PAGEINDEX_API_KEY
        self.client = PageIndexSDKClient(self.api_key)

    async def upload_document(self, file_path: str) -> str:
        try:
            result = self.client.submit_document(file_path)
        except Exception as e:
            raise PageIndexConfigurationError(f"Error occurred while uploading document: {e}")
        return result["doc_id"]

    async def get_document_tree(self, doc_id: str):
        try:
            tree = self.client.get_tree(doc_id)
        except Exception as e:
            raise PageIndexConfigurationError(f"Error occurred while retrieving document tree: {e}")
        return tree 

    async def poll_document_tree(
        self,
        doc_id: str,
        interval_seconds: int = 10,
        timeout_seconds: int = 300,
    ):
        deadline = time.monotonic() + timeout_seconds

        while True:
            try:
                return self.client.get_tree(doc_id)
            except Exception as e:
                if time.monotonic() >= deadline:
                    raise PageIndexConfigurationError(
                        "Timed out while waiting for document tree after "
                        f"{timeout_seconds} seconds: {e}"
                    ) from e

                await asyncio.sleep(interval_seconds)