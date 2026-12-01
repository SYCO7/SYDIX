from dataclasses import dataclass


@dataclass
class SafeFallback:
    answer: str
    was_corrected: bool = True
    correction_reason: str = ""


def fallback_response(reason: str = "") -> SafeFallback:
    answer = (
        "I can't reliably verify this response. "
        "Please rephrase the question or provide a reliable source."
    )
    return SafeFallback(answer=answer, was_corrected=True, correction_reason=reason)
