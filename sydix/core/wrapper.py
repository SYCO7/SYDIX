import asyncio
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional

from ..config import load_config
from ..connectors.base import BaseConnector
from ..connectors.ollama import OllamaConnector
from ..connectors.openai_compat import OpenAICompatConnector
from ..core.interceptor import Interceptor
from ..correction.fallback import fallback_response
from ..correction.rag_augment import build_rag_prompt, rag_augment
from ..correction.self_correct import self_correct
from ..detectors.confidence_probe import ConfidenceProbe
from ..detectors.nli_checker import NLIChecker
from ..detectors.self_consistency import SelfConsistency
from ..memory.pattern_store import PatternStore
from ..memory.session_memory import SessionMemory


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
                    mode=str(settings.get("mode", "auto")),
                    similarity_threshold=float(settings.get("similarity_threshold", 0.65)),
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

    def _memory_caution(self, prompt: str) -> str:
        """Build a brief system caution when prior flagged patterns exist for this topic."""
        if not self.memory:
            return ""
        topic = prompt.strip()[:120]
        if not topic:
            return ""
        reasons: list[str] = []
        if self.pattern_store:
            for entry in self.pattern_store.search(topic[:60], limit=3):
                reason = str(entry.get("reason", "")).strip()
                if reason and reason not in reasons:
                    reasons.append(reason)
        if self.session_memory:
            lowered = topic.lower()
            for entry in self.session_memory.all():
                if entry.topic.lower() == lowered or lowered in entry.topic.lower():
                    if entry.bad_claim and entry.bad_claim not in reasons:
                        reasons.append(entry.bad_claim)
        if not reasons:
            return ""
        return (
            "Previous responses on a similar prompt were flagged for: "
            + "; ".join(reasons[:3])
            + ". Only state claims you can support directly."
        )

    async def aclose(self) -> None:
        close = getattr(self.connector, "aclose", None)
        if callable(close):
            await close()

    async def chat_async(
        self,
        prompt: str,
        context: str = "",
        on_status: Optional[Callable[[str], None]] = None,
    ) -> SYDIXResponse:
        if on_status:
            on_status("Generating initial answer...")

        caution = self._memory_caution(prompt)
        effective_prompt = build_rag_prompt(prompt, context) if context.strip() else prompt
        if context.strip():
            raw_answer = await rag_augment(self.connector, prompt, context, system=caution)
        elif caution:
            raw_answer = await self.connector.chat(prompt, system=caution)
        else:
            raw_answer = await self.connector.chat(prompt)

        corrected = False
        correction_reason = ""

        for attempt in range(self.max_retries + 1):
            if on_status:
                on_status(f"Running consistency checks ({attempt + 1}/{self.max_retries + 1})...")
            detection = await self.interceptor.intercept(raw_answer, effective_prompt)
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

            if on_status:
                on_status(f"Flagged; requesting revision ({attempt + 1}/{self.max_retries})...")
            raw_answer = await self_correct(self.connector, effective_prompt, raw_answer)

        return SYDIXResponse(raw_answer, corrected, correction_reason)

    def chat(
        self,
        prompt: str,
        context: str = "",
        on_status: Optional[Callable[[str], None]] = None,
    ) -> SYDIXResponse:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            async def _run_and_close() -> SYDIXResponse:
                try:
                    return await self.chat_async(prompt, context=context, on_status=on_status)
                finally:
                    await self.aclose()

            return asyncio.run(_run_and_close())

        raise RuntimeError(
            "SYDIX.chat() cannot run inside an active event loop; "
            "use await SYDIX.chat_async(prompt)"
        )
