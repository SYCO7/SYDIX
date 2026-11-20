import pytest

from sydix.core.wrapper import SYDIX, SYDIXResponse


class FakeConnector:
    def __init__(self):
        self.calls = 0

    async def chat(self, prompt: str, system: str = "") -> str:
        self.calls += 1
        return "answer" if self.calls == 1 else "cleaned answer"


class FlagDetector:
    async def detect(self, prompt: str, response: str):
        from sydix.detectors.base import DetectionResult

        return DetectionResult(True, 1.0, "unsupported claim")


@pytest.mark.asyncio
async def test_clean_response(monkeypatch):
    guard = SYDIX("ollama/test", detectors=[], max_retries=1, memory=False)
    guard.connector = FakeConnector()
    response = await guard.chat_async("test")
    assert isinstance(response, SYDIXResponse)
    assert response.answer == "answer"
    assert response.was_corrected is False


@pytest.mark.asyncio
async def test_flagged_response_is_corrected(monkeypatch):
    guard = SYDIX("ollama/test", detectors=[FlagDetector()], max_retries=1, memory=False)
    guard.connector = FakeConnector()
    response = await guard.chat_async("test")
    assert response.was_corrected is True
    assert "unsupported claim" in response.correction_reason
