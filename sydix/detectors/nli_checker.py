import asyncio
import re

from .base import BaseDetector, DetectionResult


class NLIChecker(BaseDetector):
    def __init__(
        self,
        model_name: str = "cross-encoder/nli-deberta-v3-base",
        threshold: float = 0.7,
    ):
        self.model_name = model_name
        self.threshold = threshold
        self._classifier = None

    def _load_classifier(self):
        if self._classifier is None:
            try:
                from transformers import pipeline

                self._classifier = pipeline(
                    "text-classification",
                    model=self.model_name,
                    top_k=None,
                )
            except Exception as exc:
                raise RuntimeError(
                    "NLI model could not be loaded; install transformers and network/model access"
                ) from exc
        return self._classifier

    def _has_direct_support(self, prompt: str, response: str) -> bool:
        question_terms = {
            term for term in re.findall(r"[a-zA-Z]{4,}", prompt.lower())
            if term not in {"what", "which", "when", "where", "who", "why", "how"}
        }
        response_terms = set(re.findall(r"[a-zA-Z]{4,}", response.lower()))
        return not question_terms or bool(question_terms & response_terms)

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        if not prompt.strip() or not response.strip():
            return DetectionResult(True, 1.0, "Empty prompt or response")

        try:
            classifier = self._load_classifier()
            scores = await asyncio.to_thread(
                classifier,
                f"premise: {prompt}\nhypothesis: {response}",
                truncation=True,
            )
        except RuntimeError as exc:
            return DetectionResult(
                False,
                0.0,
                f"NLI checker unavailable: {exc}",
            )

        if isinstance(scores, list) and scores and isinstance(scores[0], list):
            score_items = scores[0]
        elif isinstance(scores, list):
            score_items = scores
        else:
            score_items = [scores]

        normalized = {}
        for score in score_items:
            if not isinstance(score, dict) or "label" not in score or "score" not in score:
                continue
            label = str(score["label"]).lower().replace("-", "_")
            normalized[label] = float(score["score"])
        contradiction = max(
            (value for label, value in normalized.items() if "contra" in label),
            default=0.0,
        )
        entailment = max(
            (value for label, value in normalized.items() if "entail" in label),
            default=0.0,
        )
        unsupported = not entailment and contradiction == 0.0
        if unsupported:
            unsupported = not self._has_direct_support(prompt, response)

        confidence = max(contradiction, 1.0 - entailment)
        flagged = contradiction >= self.threshold or (unsupported and confidence >= self.threshold)
        return DetectionResult(
            flagged=flagged,
            confidence=confidence,
            reason="Response may contradict or be unsupported by the prompt"
            if flagged
            else "NLI consistency check passed",
        )
