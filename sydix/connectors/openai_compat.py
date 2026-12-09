import os

import httpx

from .base import BaseConnector
from .transport import provider_url


class OpenAICompatConnector(BaseConnector):
    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:1234/v1",
        api_key: str | None = None,
        timeout: float = 60.0,
    ):
        self.model = model
        self.base_url = provider_url(base_url)
        self.api_key = api_key if api_key is not None else os.getenv("SYDIX_API_KEY")
        self.timeout = timeout

    async def chat(self, prompt: str, system: str = "") -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
        ) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json={"model": self.model, "messages": messages},
            )
            response.raise_for_status()
            payload = response.json()
        return payload["choices"][0]["message"]["content"]
