from dataclasses import dataclass


@dataclass
class SafeFallback:
    answer: str
    was_corrected: bool = True
    correction_reason: str = ""


def fallback_response(reason: str = "") -> SafeFallback:
    """Reserved for the correction implementation owner."""
    raise NotImplementedError("Fallback correction is implemented by Phase 2")
