import pytest

from halluguard.core.interceptor import Interceptor
from halluguard.detectors.base import DetectionResult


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
