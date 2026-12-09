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


@pytest.mark.asyncio
async def test_rag_context_status_and_memory_caution():
    class RecordingConnector:
        def __init__(self):
            self.calls = []

        async def chat(self, prompt: str, system: str = "") -> str:
            self.calls.append((prompt, system))
            return "verified from context"

    class FlagOnceDetector:
        def __init__(self):
            self.calls = 0

        async def detect(self, prompt: str, response: str):
            from sydix.detectors.base import DetectionResult

            self.calls += 1
            if self.calls == 1:
                return DetectionResult(True, 0.9, "missing citation")
            return DetectionResult(False, 1.0, "")

    connector = RecordingConnector()
    guard = SYDIX(
        "ollama/test",
        detectors=[FlagOnceDetector()],
        max_retries=0,
        memory=True,
        db_path=":memory:",
        connector=connector,
    )
    statuses = []
    first = await guard.chat_async(
        "What is the boiling point?",
        context="Water boils at 100 C at sea level.",
        on_status=statuses.append,
    )
    assert first.was_corrected is True
    assert "CONTEXT:" in connector.calls[0][0]
    assert any("Generating" in msg for msg in statuses)
    assert any("verification" in msg.lower() or "consistency" in msg.lower() for msg in statuses)

    second = await guard.chat_async("What is the boiling point?")
    assert second.was_corrected is False
    assert "missing citation" in connector.calls[1][1]
