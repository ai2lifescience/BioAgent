"""Fetch a bounded public HTML, plain text or JSON evidence source."""
from __future__ import annotations

import asyncio
import ipaddress
import os
import socket
from typing import Annotated
from urllib.parse import urljoin, urlparse

import httpx2
from agents import RunContextWrapper
from pydantic import Field

from harness.context import AgentRunContext
from tools.infrastructure.tool_support.decorators import bio_function_tool
from tools.infrastructure.tool_support.operations import invoke
from tools.infrastructure.tool_support.results import FunctionResult as Result
from tools.infrastructure.tool_support.web import (
    MAX_PAGE_BYTES as MAX_RESPONSE_BYTES,
    SearchResult,
    WebPage,
    read_page,
    save_search,
)


async def _validate_url(url: str) -> None:
    parsed = urlparse(url)
    host = parsed.hostname
    if parsed.scheme not in {"http", "https"} or not host or parsed.username is not None or parsed.password is not None:
        raise ValueError("Provide a public HTTP(S) URL without credentials.")
    if host.lower().rstrip(".") in {"localhost", "localhost.localdomain"}:
        raise ValueError("Private web addresses are not permitted.")
    try:
        addresses = {ipaddress.ip_address(host)}
    except ValueError:
        try:
            infos = await asyncio.to_thread(socket.getaddrinfo, host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            addresses = {ipaddress.ip_address(item[4][0]) for item in infos}
        except OSError:
            raise ValueError("Web hostname could not be resolved.") from None
    if not addresses or any(not address.is_global for address in addresses):
        raise ValueError("Private web addresses are not permitted.")


async def _fetch(url: str) -> WebPage:
    options = {"trust_env": True}
    if os.getenv("AGENT_DISABLE_PROXY", "").lower() in {"1", "true", "yes"}:
        options = {"trust_env": False}
    else:
        proxy = os.getenv("AGENT_PROXY") or os.getenv("ALL_PROXY") or os.getenv("all_proxy")
        if proxy:
            proxy = "socks5://" + proxy[len("socks://"):] if proxy.startswith("socks://") else proxy
            options = {"trust_env": False, "proxy": proxy}
    async with httpx2.AsyncClient(timeout=20, follow_redirects=False, **options) as client:
        for redirects in range(4):
            await _validate_url(url)
            headers = {"User-Agent": "Pipeline2Agent/1.0", "Accept": "text/html,text/plain,application/xhtml+xml,application/json"}
            async with client.stream("GET", url, headers=headers) as response:
                if 300 <= response.status_code < 400:
                    location = response.headers.get("Location")
                    if not location or redirects == 3:
                        raise ValueError("Web source has an invalid redirect or exceeded three redirects.")
                    url = urljoin(url, location)
                    continue
                response.raise_for_status()
                data = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(data) + len(chunk) > MAX_RESPONSE_BYTES:
                        raise ValueError("Web source exceeds 1.5 MB.")
                    data.extend(chunk)
                return read_page(url, response.headers.get("Content-Type", ""), data)
    raise ValueError("Web source could not be fetched.")


async def _operation(*, url: str, max_chars: int, context, query: str | None = None):
    try:
        page = await _fetch(url)
    except httpx2.HTTPError:
        raise RuntimeError("Web page request failed. Retry later.") from None
    return save_search(context, query or url, [page], limit=max_chars, total=1, match_query=query is not None)


@bio_function_tool(timeout=120)
async def web_fetch(
    ctx: RunContextWrapper[AgentRunContext],
    url: Annotated[str, Field(min_length=1, max_length=4000)],
    max_chars: Annotated[int, Field(ge=100, le=60000)] = 20000,
    query: Annotated[str | None, Field(min_length=1, max_length=1000)] = None,
) -> Result[SearchResult]:
    """Read one public HTML, plain text or JSON URL and save bounded evidence.
    Supply query to select an excerpt and check word coverage in the body.
    retrieval_status reports matched, partial or no_match. A title alone is insufficient.
    """
    arguments = {"url": url, "max_chars": max_chars}
    if query is not None:
        arguments["query"] = query
    return await invoke(ctx.context, "web_fetch", _operation, arguments, Result[SearchResult])


__all__ = ["web_fetch"]
