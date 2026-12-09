"""Transport policy shared by provider connectors."""
from ipaddress import ip_address
from urllib.parse import urlsplit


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
