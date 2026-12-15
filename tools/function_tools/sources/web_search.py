"""Self-contained SDK capability: web_search."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import os
import re
from typing import Annotated

import httpx2
from agents import RunContextWrapper
from pydantic import Field

from harness.context import AgentRunContext
from tools.infrastructure.tool_support.decorators import bio_function_tool
from tools.infrastructure.tool_support.operations import invoke
from tools.infrastructure.tool_support.results import FunctionResult as Result
from tools.infrastructure.tool_support.web import (
    VERIFICATION_ERROR,
    VERIFICATION_REQUIRED,
    SearchResult,
    WebPage,
    check_search_response,
    save_search,
)


MAX_RESPONSE_BYTES = 4 * 1024 * 1024


@dataclass
class _SearchState:
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    challenged: bool = False


async def request(url: str, params: dict) -> str:
    options = {"trust_env": True}
    if os.getenv("AGENT_DISABLE_PROXY", "").lower() in {"1", "true", "yes"}:
        options = {"trust_env": False}
    else:
        proxy = os.getenv("AGENT_PROXY") or os.getenv("ALL_PROXY") or os.getenv("all_proxy")
        if proxy:
            # HTTPX uses the explicit SOCKS version, unlike requests' socks alias.
            proxy = "socks5://" + proxy[len("socks://"):] if proxy.startswith("socks://") else proxy
            options = {"trust_env": False, "proxy": proxy}
    async with httpx2.AsyncClient(timeout=20, follow_redirects=False, **options) as client:
        async with client.stream("GET", url, params=params, headers={"User-Agent": "Pipeline2Agent/1.0"}) as response:
            chunks = bytearray()
            async for chunk in response.aiter_bytes():
                if len(chunks) + len(chunk) > MAX_RESPONSE_BYTES:
                    raise ValueError("Search response exceeds 4 MB.")
                chunks.extend(chunk)
            body = chunks.decode("utf-8", errors="replace")
            check_search_response(response.status_code, body)
            return body


async def _operation(*, query: str, domains: list[str], max_sources: int, context):
    from bs4 import BeautifulSoup
    from urllib.parse import parse_qs, urlparse
    normalized = [domain.lower().strip() for domain in domains]
    if any(not re.fullmatch(r"[a-z0-9.-]+", domain) for domain in normalized):
        raise ValueError("domains must contain hostnames only.")
    term = query + (" (" + " OR ".join(f"site:{d}" for d in normalized) + ")" if normalized else "")
    html = await request("https://html.duckduckgo.com/html/", {"q": term})
    soup = BeautifulSoup(html, "html.parser")
    found, seen = [], set()
    for node in soup.select(".result"):
        link = node.select_one("a.result__a")
        if link is None:
            continue
        url = str(link.get("href", ""))
        if url.startswith("//"):
            url = "https:" + url
        parsed = urlparse(url)
        if parsed.hostname in {"duckduckgo.com", "www.duckduckgo.com"}:
            # parse_qs already decodes the wrapper. Keep the target's own escapes.
            url = parse_qs(parsed.query).get("uddg", [url])[0]
            parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or url in seen:
            continue
        if normalized and not any(parsed.hostname == d or parsed.hostname.endswith("." + d) for d in normalized):
            continue
        snippet = node.select_one(".result__snippet")
        found.append(WebPage(url, link.get_text(" ", strip=True), snippet.get_text(" ", strip=True) if snippet else ""))
        seen.add(url)
        if len(found) >= max_sources:
            break
    # Search snippets only; no hidden page downloads or model calls.
    return save_search(context, query, found, limit=4000, total=None)


@bio_function_tool(timeout=60)
async def web_search(
    ctx: RunContextWrapper[AgentRunContext],
    query: Annotated[str, Field(min_length=3, max_length=1000)],
    domains: Annotated[list[str] | None, Field(max_length=10)] = None,
    max_sources: Annotated[int, Field(ge=1, le=10)] = 5,
) -> Result[SearchResult]:
    """Search titles, URLs and snippets and save evidence without fetching pages.
    retrieval_status reports query word coverage in the best single snippet.
    Stop after browser verification and use a known public URL or a literature search.
    """
    # Coordinate on the host because each isolated call gets a fresh worker.
    # The lock also covers simultaneous requests queued before the first challenge.
    state = getattr(ctx.context, "_web_search_state", None)
    if state is None:
        state = ctx.context._web_search_state = _SearchState()
    async with state.lock:
        if state.challenged:
            raise ValueError(VERIFICATION_ERROR)
        arguments = {"query": query, "domains": domains or [], "max_sources": max_sources}
        try:
            return await invoke(ctx.context, "web_search", _operation, arguments, Result[SearchResult])
        except ValueError as exc:
            # The worker wraps the original message with its exception name.
            if VERIFICATION_REQUIRED in str(exc):
                state.challenged = True
            raise


__all__ = ["web_search"]
