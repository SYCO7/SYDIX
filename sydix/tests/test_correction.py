import pytest

from sydix.correction.fallback import fallback_response
from sydix.correction.self_correct import self_correct


class FakeConnector:
    async def chat(self, prompt: str, system: str = "") -> str:
        return "corrected"


@pytest.mark.asyncio
async def test_fallback_response_is_safe():
    response = fallback_response("detector disagreement")
    assert response.was_corrected is True
    assert "reliably verify" in response.answer
    assert response.correction_reason == "detector disagreement"


@pytest.mark.asyncio
async def test_self_correct_reprompts():
    answer = await self_correct(FakeConnector(), "Question", "Bad answer")
    assert answer == "corrected"
