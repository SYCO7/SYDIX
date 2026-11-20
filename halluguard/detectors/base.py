from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class DetectionResult:
    flagged: bool
    confidence: float
    reason: str


class BaseDetector(ABC):
    @abstractmethod
    async def detect(self, prompt: str, response: str) -> DetectionResult:
        """Detect whether a response is potentially hallucinated."""
