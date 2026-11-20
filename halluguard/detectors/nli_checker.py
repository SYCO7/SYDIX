from .base import BaseDetector, DetectionResult


class NLIChecker(BaseDetector):
    """Phase 1 placeholder owned by the NLI detector developer."""

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        return DetectionResult(
            flagged=False,
            confidence=0.0,
            reason="NLI checker is not implemented in Phase 1",
        )
