from abc import ABC, abstractmethod


class BaseConnector(ABC):
    @abstractmethod
    async def chat(self, prompt: str, system: str = "") -> str:
        """Send one chat prompt and return the response text."""
