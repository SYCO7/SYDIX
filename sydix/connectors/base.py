from abc import ABC, abstractmethod
import asyncio
from typing import Optional

import httpx


class BaseConnector(ABC):
    @abstractmethod
    async def chat(self, prompt: str, system: str = "") -> str:
        """Send one chat prompt and return the response text."""

    async def aclose(self) -> None:
        """Release any underlying network resources."""
        return None


class PooledHTTPConnector(BaseConnector):
    """Base connector providing loop-aware httpx.AsyncClient pooling."""

    def __init__(self, timeout: float = 60.0, headers: Optional[dict[str, str]] = None):
        self.timeout = timeout
        self._headers = dict(headers or {})
        self._client: Optional[httpx.AsyncClient] = None
        self._client_loop: Optional[asyncio.AbstractEventLoop] = None

    def _get_client(self) -> httpx.AsyncClient:
        loop = asyncio.get_running_loop()
        if (
            self._client is None
            or self._client.is_closed
            or self._client_loop is not loop
            or self._client_loop.is_closed()
        ):
            self._client = httpx.AsyncClient(timeout=self.timeout, headers=self._headers)
            self._client_loop = loop
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
        self._client = None
        self._client_loop = None
