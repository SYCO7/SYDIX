import asyncio
from dataclasses import dataclass
from typing import Iterable, List, Optional

from ..connectors.base import BaseConnector
from ..connectors.ollama import OllamaConnector
from ..connectors.openai_compat import OpenAICompatConnector
from ..core.interceptor import Interceptor
from ..detectors.confidence_probe import ConfidenceProbe
from ..detectors.nli_checker import NLIChecker
from ..detectors.self_consistency import SelfConsistency
from ..memory.session_memory import SessionMemory


@dataclass
class HalluResponse:
    answer: str
    was_corrected: bool = False
    correction_reason: str = ""


class HalluGuard:
    def __init__(
        self,
        model: str,
        detectors: Optional[List[str]] = None,
        max_retries: int = 3,
        memory: bool = True,
    ):
        self.model = model
        self.max_retries = max_retries
        self.memory = memory
        self.connector = self._make_connector(model)
        detector_names = detectors or []
        self.detectors = self._make_detectors(detector_names)
        self.interceptor = Interceptor(self.detectors)
        self.session_memory = SessionMemory() if memory else None

    @staticmethod
    def _make_connector(model: str) -> BaseConnector:
        if model.startswith("ollama/"):
            return OllamaConnector(model.split("/", 1)[1])
        if model.startswith("openai/"):
            return OpenAICompatConnector(model.split("/", 1)[1])
        return OllamaConnector(model)

    def _make_detectors(self, names: Iterable[str]) -> list:
        result = []
        for item in names:
            if not isinstance(item, str):
                result.append(item)
                continue
            name = item
            key = name.lower().strip()
            if key in {"nli", "nli_checker"}:
                result.append(NLIChecker())
            elif key in {"self_consistency", "consistency"}:
                result.append(SelfConsistency(self.connector))
            elif key in {"confidence", "confidence_probe"}:
                result.append(ConfidenceProbe(self.connector))
        return result

    async def chat_async(self, prompt: str) -> HalluResponse:
        raw_answer = await self.connector.chat(prompt)
        corrected = False
        correction_reason = ""

        for attempt in range(self.max_retries + 1):
            detection = await self.interceptor.intercept(raw_answer, prompt)
            if not detection["flagged"]:
                return HalluResponse(raw_answer, corrected, correction_reason)

            correction_reason = "; ".join(detection["reasons"])
            corrected = True
            topic = prompt.strip()[:120]
            if self.session_memory:
                self.session_memory.add(topic, correction_reason)

            if attempt >= self.max_retries:
                return HalluResponse(
                    "I can't reliably verify this response. Please rephrase or provide a source.",
                    True,
                    correction_reason,
                )

            correction_prompt = (
                f"{prompt}\n\nA previous answer may be inaccurate: {raw_answer}\n"
                "Please answer again and verify every factual claim."
            )
            raw_answer = await self.connector.chat(correction_prompt)

        return HalluResponse(raw_answer, corrected, correction_reason)

    def chat(self, prompt: str) -> HalluResponse:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.chat_async(prompt))

        raise RuntimeError(
            "HalluGuard.chat() cannot run inside an active event loop; "
            "use await HalluGuard.chat_async(prompt)"
        )
