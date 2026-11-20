from .base import BaseDetector, DetectionResult


class ConfidenceProbe(BaseDetector):
    """Phase 1 placeholder owned by the confidence probe developer."""

    def __init__(self, connector=None, threshold: float = 0.5):
        self.connector = connector
        self.threshold = threshold

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        return DetectionResult(
            flagged=False,
            confidence=0.0,
            reason="Confidence probe is not implemented in Phase 1",
        )
