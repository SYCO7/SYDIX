import pytest

from sydix.core.interceptor import Interceptor
from sydix.detectors.base import DetectionResult


class PassDetector:
    async def detect(self, prompt: str, response: str):
        return DetectionResult(False, 1.0, "")


class FailDetector:
    async def detect(self, prompt: str, response: str):
        return DetectionResult(True, 0.9, "contradiction")


@pytest.mark.asyncio
async def test_interceptor_runs_detectors_concurrently():
    result = await Interceptor([PassDetector(), FailDetector()]).intercept(
        "The sky is green.", "test prompt"
    )
    assert result["flagged"] is True
    assert "contradiction" in result["reasons"]


@pytest.mark.asyncio
async def test_self_consistency_auto_handles_paraphrase_numbers_and_negations():
    from sydix.detectors.self_consistency import SelfConsistency

    class SeqConnector:
        def __init__(self, replies):
            self._replies = iter(replies)

        async def chat(self, prompt: str, system: str = "") -> str:
            return next(self._replies)

    paraphrase = SelfConsistency(
        SeqConnector([
            "A dense yellow metal, gold has atomic number 79.",
            "Gold has atomic number 79 and is a dense yellow metal.",
        ]),
        samples=3,
        threshold=0.67,
        mode="auto",
    )
    verdict = await paraphrase.detect(
        "Describe gold.",
        "Gold is a dense yellow metal with atomic number 79.",
    )
    assert verdict.flagged is False

    bad_year = SelfConsistency(
        SeqConnector([
            "The Eiffel Tower opened in 1899 in Paris France.",
            "The Eiffel Tower opened in 1899 in Paris France.",
        ]),
        samples=3,
        threshold=0.67,
        mode="auto",
    )
    assert (await bad_year.detect(
        "When did it open?",
        "The Eiffel Tower opened in 1889 in Paris France.",
    )).flagged is True

    flipped_neg = SelfConsistency(
        SeqConnector([
            "Water is not safe to drink after proper boiling.",
            "Water is not safe to drink after proper boiling.",
        ]),
        samples=3,
        threshold=0.67,
        mode="auto",
    )
    assert (await flipped_neg.detect(
        "Is boiled water safe?",
        "Water is safe to drink after proper boiling.",
    )).flagged is True
