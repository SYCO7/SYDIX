import re

from .base import BaseDetector, DetectionResult


class SelfConsistency(BaseDetector):
    def __init__(self, connector=None, samples: int = 3, threshold: float = 0.67):
        self.connector = connector
        self.samples = samples
        self.threshold = threshold

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        if self.connector is None:
            return DetectionResult(False, 1.0, "")

        outputs = [response]
        for _ in range(max(0, self.samples - 1)):
            outputs.append(await self.connector.chat(prompt))

        normalized = [re.sub(r"\s+", " ", item.strip().lower()) for item in outputs]
        agreement = max(normalized.count(item) for item in normalized) / len(normalized)
        flagged = agreement < self.threshold
        return DetectionResult(
            flagged=flagged,
            confidence=agreement,
            reason="Responses disagree across consistency samples"
            if flagged
            else "Self-consistency check passed",
        )
