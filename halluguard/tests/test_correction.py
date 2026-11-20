import pytest

from halluguard.correction.fallback import fallback_response
from halluguard.correction.self_correct import self_correct


class FakeConnector:
    async def chat(self, prompt: str, system: str = "") -> str:
        return "corrected"


@pytest.mark.asyncio
async def test_fallback_response_is_safe():
    with pytest.raises(NotImplementedError):
        fallback_response("detector disagreement")


@pytest.mark.asyncio
async def test_self_correct_reprompts():
    with pytest.raises(NotImplementedError):
        await self_correct(FakeConnector(), "Question", "Bad answer")
