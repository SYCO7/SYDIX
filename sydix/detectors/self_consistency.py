import re

from .base import BaseDetector, DetectionResult

VALID_MODES = frozenset({"auto", "exact", "similarity"})
_FILLER_WORDS = frozenset({"a", "an", "the", "is", "are", "was", "were", "of", "in", "on", "to", "for", "that", "it"})
_NEGATION_WORDS = frozenset({"no", "not", "never", "none", "neither", "cannot", "cant", "wont", "isnt", "arent", "dont", "doesnt"})


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip().lower())


def _numbers(text: str) -> list[str]:
    return sorted(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def _tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower().replace("'", ""))
    filtered = {word for word in words if word not in _FILLER_WORDS}
    return filtered or set(words)


def _negations(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower().replace("'", ""))
    return {word for word in words if word in _NEGATION_WORDS}


def answers_agree(
    reference: str,
    candidate: str,
    mode: str = "auto",
    similarity_threshold: float = 0.65,
) -> bool:
    """Compare two model answers according to exact, similarity, or auto mode."""
    ref_norm = _normalize(reference)
    cand_norm = _normalize(candidate)
    if ref_norm == cand_norm:
        return True
    if not ref_norm or not cand_norm:
        return False

    if mode == "exact":
        return False
    if mode == "auto" and min(len(ref_norm.split()), len(cand_norm.split())) <= 5:
        return False

    if _numbers(ref_norm) != _numbers(cand_norm):
        return False
    if _negations(ref_norm) != _negations(cand_norm):
        return False

    ref_tokens = _tokens(ref_norm)
    cand_tokens = _tokens(cand_norm)
    union = ref_tokens | cand_tokens
    if not union:
        return False
    return (len(ref_tokens & cand_tokens) / len(union)) >= similarity_threshold


class SelfConsistency(BaseDetector):
    def __init__(
        self,
        connector=None,
        samples: int = 3,
        threshold: float = 0.67,
        mode: str = "auto",
        similarity_threshold: float = 0.65,
    ):
        if mode not in VALID_MODES:
            raise ValueError(f"Unknown consistency mode: {mode}")
        if not 0 <= similarity_threshold <= 1:
            raise ValueError("similarity_threshold must be between 0 and 1")
        self.connector = connector
        self.samples = samples
        self.threshold = threshold
        self.mode = mode
        self.similarity_threshold = similarity_threshold

    async def detect(self, prompt: str, response: str) -> DetectionResult:
        if self.connector is None:
            return DetectionResult(False, 1.0, "")

        outputs = [response]
        for _ in range(max(0, self.samples - 1)):
            outputs.append(await self.connector.chat(prompt))

        agreements = sum(
            1
            for candidate in outputs
            if answers_agree(
                outputs[0],
                candidate,
                mode=self.mode,
                similarity_threshold=self.similarity_threshold,
            )
        )
        agreement = agreements / len(outputs)
        flagged = agreement < self.threshold
        return DetectionResult(
            flagged=flagged,
            confidence=agreement,
            reason="Responses disagree across consistency samples"
            if flagged
            else "Self-consistency check passed",
        )
