import os

from .base import PooledHTTPConnector
from .transport import post_json_with_retry, provider_url


class OpenAICompatConnector(PooledHTTPConnector):
    def __init__(
        self,
        model: str,
        base_url: str = "http://localhost:1234/v1",
        api_key: str | None = None,
        timeout: float = 60.0,
        max_attempts: int = 3,
        backoff_base: float = 0.5,
    ):
        self.model = model
        self.base_url = provider_url(base_url)
        self.api_key = api_key if api_key is not None else os.getenv("SYDIX_API_KEY")
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        super().__init__(timeout=timeout, headers=headers)

    async def chat(self, prompt: str, system: str = "") -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = await post_json_with_retry(
            self._get_client(),
            f"{self.base_url}/chat/completions",
            {"model": self.model, "messages": messages},
            max_attempts=self.max_attempts,
            backoff_base=self.backoff_base,
        )
        return payload["choices"][0]["message"]["content"]
