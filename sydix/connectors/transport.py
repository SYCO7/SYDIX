"""Transport policy and resilient HTTP helpers shared by provider connectors."""
import asyncio
from ipaddress import ip_address
from typing import Any, Optional
from urllib.parse import urlsplit

import httpx

RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})
MAX_RETRY_AFTER_SECONDS = 10.0


def provider_url(value: str) -> str:
    url = urlsplit(value)
    host = url.hostname
    if not host or url.username is not None or url.password is not None or url.query or url.fragment:
        raise ValueError("Use a provider URL without credentials, query, or fragment")
    if url.scheme == "https":
        return value.rstrip("/")
    try:
        local = ip_address(host).is_loopback
    except ValueError:
        local = host == "localhost"
    if url.scheme != "http" or not local:
        raise ValueError("Non-loopback provider URLs require HTTPS")
    return value.rstrip("/")


def _retry_delay(response: Optional[httpx.Response], attempt: int, backoff_base: float) -> float:
    if response is not None:
        raw_after = response.headers.get("Retry-After")
        if raw_after is not None:
            try:
                parsed = float(raw_after.strip())
                if parsed >= 0:
                    return min(parsed, MAX_RETRY_AFTER_SECONDS)
            except ValueError:
                pass
    return min(backoff_base * (2 ** attempt), MAX_RETRY_AFTER_SECONDS)


async def post_json_with_retry(
    client: httpx.AsyncClient,
    url: str,
    payload: dict[str, Any],
    max_attempts: int = 3,
    backoff_base: float = 0.5,
) -> dict[str, Any]:
    """POST JSON payload with bounded retry on 429/5xx and transient transport errors."""
    attempts = max(1, int(max_attempts))
    for attempt in range(attempts):
        try:
            response = await client.post(url, json=payload)
        except httpx.TransportError:
            if attempt + 1 >= attempts:
                raise
            await asyncio.sleep(_retry_delay(None, attempt, backoff_base))
            continue

        if response.status_code in RETRYABLE_STATUS_CODES and attempt + 1 < attempts:
            await asyncio.sleep(_retry_delay(response, attempt, backoff_base))
            continue

        response.raise_for_status()
        return response.json()

    raise RuntimeError("Exhausted retry attempts without response")
