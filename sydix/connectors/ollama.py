from .base import PooledHTTPConnector
from .transport import post_json_with_retry, provider_url


class OllamaConnector(PooledHTTPConnector):
    def __init__(
        self,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434",
        timeout: float = 60.0,
        max_attempts: int = 3,
        backoff_base: float = 0.5,
    ):
        self.model = model
        self.base_url = provider_url(base_url)
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        super().__init__(timeout=timeout)

    async def chat(self, prompt: str, system: str = "") -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = await post_json_with_retry(
            self._get_client(),
            f"{self.base_url}/api/chat",
            {"model": self.model, "messages": messages, "stream": False},
            max_attempts=self.max_attempts,
            backoff_base=self.backoff_base,
        )
        return payload["message"]["content"]
