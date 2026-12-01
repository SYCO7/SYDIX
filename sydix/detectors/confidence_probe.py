from .base import BaseDetector, DetectionResult


class ConfidenceProbe(BaseDetector):
    def __init__(self, connector=None, threshold: float = 0.5):
        self.connector = connector
        self.threshold = threshold

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        if self.connector is None:
            return DetectionResult(False, 1.0, "Confidence probe has no connector")

        probe = (
            "Return exactly one word: CONFIDENT or UNCERTAIN.\n"
            f"Question: {prompt}\n"
            f"Answer: {response}\n"
            "Is the answer well-supported and likely to be factually correct?"
        )
        verdict = (await self.connector.chat(probe)).strip().lower()
        uncertain = "uncertain" in verdict or "not confident" in verdict
        confident = "confident" in verdict and not uncertain
        confidence = 0.0 if uncertain else (1.0 if confident else 0.5)
        flagged = confidence < (1.0 - self.threshold)
        return DetectionResult(
            flagged=flagged,
            confidence=confidence,
            reason="Model confidence probe indicates uncertainty"
            if flagged
            else "Confidence probe passed",
        )
