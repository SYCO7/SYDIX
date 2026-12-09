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
        if verdict not in {"confident", "uncertain"}:
            raise ValueError("Confidence probe returned an invalid verdict")
        confidence = float(verdict == "confident")
        flagged = confidence < self.threshold
        return DetectionResult(
            flagged=flagged,
            confidence=confidence,
            reason="Model confidence probe indicates uncertainty"
            if flagged
            else "Confidence probe passed",
        )
