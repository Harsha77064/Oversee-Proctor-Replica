"""The client's network address, for rate limits and the audit log."""
from __future__ import annotations

from typing import Mapping

from .config import config


def client_ip(peer: str, headers: Mapping[str, str]) -> str:
    """With TRUST_PROXY (production, behind Caddy), the address the proxy saw: the LAST entry of
    X-Forwarded-For, which the proxy appends. Earlier entries come from the client and can be faked.
    Without a trusted proxy the header is ignored and the connection's own address is used."""
    if config.trust_proxy:
        forwarded = [p.strip() for p in (headers.get("x-forwarded-for") or "").split(",") if p.strip()]
        if forwarded:
            return forwarded[-1]
    return peer
