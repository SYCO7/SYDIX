import asyncio
from dataclasses import dataclass
from typing import Iterable, List, Optional

from ..config import load_config
from ..connectors.base import BaseConnector
from ..connectors.ollama import OllamaConnector
from ..connectors.openai_compat import OpenAICompatConnector
from ..core.interceptor import Interceptor
from ..detectors.confidence_probe import ConfidenceProbe
from ..detectors.nli_checker import NLIChecker
from ..detectors.self_consistency import SelfConsistency
from ..memory.session_memory import SessionMemory
from ..memory.pattern_store import PatternStore
from ..correction.fallback import fallback_response
from ..correction.self_correct import self_correct


@dataclass
class SYDIXResponse:
    answer: str
    was_corrected: bool = False
    correction_reason: str = ""


class SYDIX:
    def __init__(
        self,
        model: str | None = None,
        detectors: Optional[List[str]] = None,
        max_retries: int | None = None,
        memory: bool | None = None,
        config_path: str | None = None,
        db_path: str | None = None,
        connector: BaseConnector | None = None,
    ):
        self.config = load_config(config_path)
        model_config = self.config["model"]
        self.model = model or model_config["default"]
        self.max_retries = (
            max_retries if max_retries is not None
            else int(self.config["correction"]["max_retries"])
        )
        if type(self.max_retries) is not int or not 0 <= self.max_retries <= 10:
            raise ValueError("max_retries must be an integer between 0 and 10")
        if memory is None:
            memory = bool(self.config["memory"]["enabled"])
        self.memory = memory
        self.connector = connector if connector is not None else self._make_connector(
            self.model,
            model_config["ollama_url"],
            model_config["openai_compat_url"],
        )
        if detectors is None:
            detector_names = [
                name for name, settings in self.config["detectors"].items()
                if settings.get("enabled", False)
            ]
        else:
            detector_names = detectors
        self.detectors = self._make_detectors(detector_names)
        self.interceptor = Interceptor(self.detectors)
        self.session_memory = SessionMemory() if memory else None
        self.pattern_store = (
            PatternStore(db_path or self.config["memory"]["database"])
            if memory else None
        )

    @staticmethod
    def _make_connector(
        model: str,
        ollama_url: str = "http://localhost:11434",
        openai_url: str = "http://localhost:1234/v1",
    ) -> BaseConnector:
        if model.startswith("ollama/"):
            return OllamaConnector(model.split("/", 1)[1], base_url=ollama_url)
        if model.startswith("openai/"):
            return OpenAICompatConnector(model.split("/", 1)[1], base_url=openai_url)
        return OllamaConnector(model, base_url=ollama_url)

    def _make_detectors(self, names: Iterable[str]) -> list:
        result = []
        for item in names:
            if not isinstance(item, str):
                if not callable(getattr(item, "detect", None)):
                    raise ValueError("Custom detectors must implement detect()")
                result.append(item)
                continue
            name = item
            key = name.lower().strip()
            if key in {"nli", "nli_checker"}:
                settings = self.config["detectors"]["nli"]
                result.append(NLIChecker(settings["model"], float(settings["threshold"])))
            elif key in {"self_consistency", "consistency"}:
                settings = self.config["detectors"]["self_consistency"]
                result.append(SelfConsistency(
                    self.connector,
                    int(settings["samples"]),
                    float(settings["threshold"]),
                ))
            elif key in {"confidence", "confidence_probe"}:
                settings = self.config["detectors"]["confidence_probe"]
                result.append(ConfidenceProbe(
                    self.connector,
                    float(settings["threshold"]),
                ))
            else:
                raise ValueError(f"Unknown detector: {name}")
        return result

    async def chat_async(self, prompt: str) -> SYDIXResponse:
        raw_answer = await self.connector.chat(prompt)
        corrected = False
        correction_reason = ""

        for attempt in range(self.max_retries + 1):
            detection = await self.interceptor.intercept(raw_answer, prompt)
            if not detection["flagged"]:
                return SYDIXResponse(raw_answer, corrected, correction_reason)

            correction_reason = "; ".join(detection["reasons"])
            corrected = True
            topic = prompt.strip()[:120]
            if self.session_memory:
                self.session_memory.add(topic, correction_reason)
            if self.pattern_store:
                self.pattern_store.add(topic, correction_reason, raw_answer)

            if attempt >= self.max_retries:
                safe = fallback_response(correction_reason)
                return SYDIXResponse(
                    safe.answer,
                    safe.was_corrected,
                    safe.correction_reason,
                )

            raw_answer = await self_correct(self.connector, prompt, raw_answer)

        return SYDIXResponse(raw_answer, corrected, correction_reason)

    def chat(self, prompt: str) -> SYDIXResponse:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.chat_async(prompt))

        raise RuntimeError(
            "SYDIX.chat() cannot run inside an active event loop; "
            "use await SYDIX.chat_async(prompt)"
        )
