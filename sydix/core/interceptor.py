import asyncio
from typing import Iterable, List


class Interceptor:
    def __init__(self, detectors: Iterable[object]):
        self.detectors = list(detectors)

    async def intercept(self, raw_output: str, prompt: str = "") -> dict:
        if not self.detectors:
            return {"flagged": False, "reasons": []}

        tasks = []
        for detector in self.detectors:
            if hasattr(detector, "detect"):
                tasks.append(detector.detect(prompt, raw_output))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        reasons: List[str] = []
        for result in results:
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, Exception):
                raise RuntimeError("Detector failed; answer withheld") from result
            if type(getattr(result, "flagged", None)) is not bool:
                raise RuntimeError("Invalid detector verdict; answer withheld")
            if result.flagged:
                reason = getattr(result, "reason", "") or result.__class__.__name__
                reasons.append(reason)

        return {"flagged": bool(reasons), "reasons": reasons}


async def intercept(
    raw_output: str, detectors: Iterable[object], prompt: str = ""
) -> dict:
    return await Interceptor(detectors).intercept(raw_output, prompt)
