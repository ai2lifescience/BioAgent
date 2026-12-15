"""Response checks and evidence previews shared by public web retrieval tools."""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
from email.message import Message
import hashlib
import json
import re
from typing import Literal, NamedTuple
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from pydantic import Field

from .artifacts import output, write_json
from .evidence import EvidenceRecord
from .results import FunctionContract


MAX_PAGE_BYTES = 1_500_000
VERIFICATION_REQUIRED = "Search provider requires browser verification."
VERIFICATION_ERROR = (
    f"{VERIFICATION_REQUIRED} Stop web_search for this run. "
    "Use web_fetch with a known public URL or pubmed_search for literature."
)


def check_search_response(status: int, body: str) -> None:
    html = body.lower()
    # A normal search snippet can itself discuss browser challenges.
    challenge = "result__a" not in html and any(marker in html for marker in (
        "challenge-form", "anomaly-modal", "duckduckgo.com/anomaly.js",
        "unfortunately, bots use duckduckgo too",
    ))
    if status == 202 or challenge:
        raise ValueError(VERIFICATION_ERROR)
    if not 200 <= status < 300:
        raise ValueError(f"Search endpoint returned HTTP {status}.")


def _invalid_constant(value: str):
    # The standard decoder otherwise accepts non-JSON NaN and infinities.
    raise ValueError("Invalid JSON constant.")


class WebPage(NamedTuple):
    url: str
    title: str
    text: str
    json_no_results: bool | None = None


def read_page(url: str, content_type: str, data: bytes | bytearray) -> WebPage:
    """Validate the full response before making any potentially clipped excerpt."""
    if len(data) > MAX_PAGE_BYTES:
        raise ValueError("Web source exceeds 1.5 MB.")
    media = content_type.partition(";")[0].strip().lower()
    if media == "application/json" or re.fullmatch(r"application/[a-z0-9][a-z0-9!#$&^_.+-]*\+json", media):
        try:
            text = data.decode("utf-8-sig")
            payload = json.loads(text, parse_constant=_invalid_constant, parse_int=str, parse_float=str)
        except (ValueError, RecursionError):
            raise ValueError("Web source contains invalid UTF-8 JSON.") from None
        # Preserve number precision, literal markup, and whitespace in string values.
        return WebPage(url, url, text, _empty_json_response(payload))
    if media not in {"text/html", "text/plain", "application/xhtml+xml"}:
        raise ValueError("Web source must be HTML, plain text or JSON.")
    headers = Message()
    headers["Content-Type"] = content_type
    try:
        text = data.decode(headers.get_content_charset("utf-8"), errors="replace")
    except LookupError:
        text = data.decode("utf-8", errors="replace")
    title = ""
    if media != "text/plain":
        soup = BeautifulSoup(text, "html.parser")
        if soup.title:
            title = soup.title.get_text(" ", strip=True)
        for element in soup(["title", "script", "style", "nav", "footer", "noscript"]):
            element.decompose()
        text = " ".join(soup.get_text(" ", strip=True).split())
    if not text.strip() and not title:
        raise ValueError("Web page has no readable text.")
    return WebPage(url, title or url, text.strip())


class SearchResult(FunctionContract):
    query: str
    evidence_path: str
    sources: list[EvidenceRecord]
    returned: int
    total: int | None = None
    truncated: bool
    retrieval_status: Literal["matched", "partial", "no_match"] | None = None
    matched_terms: list[str] = Field(default_factory=list)
    missing_terms: list[str] = Field(default_factory=list)


# Narrow provider messages, including forms that echo the requested search terms.
# A negative finding such as "no significant association found" is still evidence.
_NO_RESULTS = re.compile(
    r"\b(?:warning:\s*)?no\s+(?:"
    r"(?:results?|match(?:es)?|hits?|records?)\b"
    r"(?:\s+(?:(?:was|were|is|are)\s+)?found\b|(?=\s+for\b|\s*(?:[.!:]|$)))"
    r"|(?:[\w.-]{1,32}\s+){1,4}(?:is|are)\s+found(?=\s+for\b))"
    r"""(?:(?:\s+for\b:?|:)[ \t]*(?:"[^"\n]*"|'[^'\n]*'|[^.!?,;\n]+))?"""
    r"[.!:]?(?:\s*please try again\.?)?",
    re.IGNORECASE,
)


def _empty_json_response(payload) -> bool:
    """Only treat a status message as definitive in the absence of record data."""
    if isinstance(payload, str):
        return bool(_NO_RESULTS.fullmatch(payload.strip()))
    if not isinstance(payload, dict):
        return False
    messages = {"message", "error", "warning", "status", "detail"}
    metadata = messages | {"query", "q", "count", "total", "code"}
    if any(value and key.lower() not in metadata for key, value in payload.items()):
        return False
    return any(
        (key.lower() in messages and isinstance(value, str) and _NO_RESULTS.fullmatch(value.strip()))
        or (key.lower() in {"results", "records", "hits", "matches"} and value == [])
        for key, value in payload.items()
    )


def _scoring_text(page: WebPage, query: str) -> str:
    """Mask notices without changing offsets into the original evidence."""
    if page.json_no_results is not None:
        return "" if page.json_no_results else page.text
    text = _NO_RESULTS.sub(lambda m: " " * len(m[0]), page.text)
    if text == page.text:
        return text
    # A provider may echo the query before the notice, e.g. "Atlas. No match."
    remaining = text.strip(" \n\r\t.!:'\"")
    if not remaining or (
        text.endswith(" ") and (remaining.casefold() == query.casefold() or re.fullmatch(r"[\w.-]+", remaining))
    ):
        return ""
    return text


def _excerpt(text: str, terms: set[str], limit: int) -> tuple[int, set[str]]:
    """Find a window with the most distinct complete query words in one pass."""
    if not terms:
        return 0, set()
    latest = OrderedDict()
    start, best = 0, set()
    for token in re.finditer(r"\w+", text):
        word = token.group().casefold()
        if word not in terms or len(token.group()) > limit:
            continue
        latest[word] = token.start()
        latest.move_to_end(word)
        while token.end() - next(iter(latest.values())) > limit:
            latest.popitem(last=False)
        if len(latest) > len(best):
            best = set(latest)
            first = next(iter(latest.values()))
            start = max(0, token.end() - limit, first - 200)
            if best == terms:
                break
    start = min(start, max(0, len(text) - limit))
    return start, best


def save_search(context, query: str, pages: list[WebPage], *, limit: int, total: int | None, match_query=True):
    """Score the best single body, without combining unrelated snippets or titles."""
    terms = list(dict.fromkeys(re.findall(r"\w+", query.casefold()))) if match_query else []
    wanted, best = set(terms), set()
    records, preview = [], []
    has_body = False
    truncated = total is not None and total > len(pages)
    for page in pages:
        body = _scoring_text(page, query)
        has_body |= bool(body)
        start, matched = _excerpt(body, wanted, limit)
        if len(matched) > len(best):
            best = matched
        text = page.text[start:start + limit]
        offset = _excerpt(body[start:start + limit], wanted, 1000)[0] if len(text) > 1000 else 0
        summary = text[offset:offset + 1000]
        truncated |= len(page.text) > len(summary)
        record = EvidenceRecord(
            id="ev_" + hashlib.sha256((page.url + "\n" + text).encode()).hexdigest()[:20],
            title=page.title[:300], url=page.url, source=urlparse(page.url).hostname,
            text=text, retrieved_at=datetime.now(timezone.utc).isoformat(),
        ).model_dump(mode="json")
        records.append(record)
        preview.append({**record, "text": summary})

    file = write_json(context, "evidence.json", {"schema_version": 1, "sources": records})
    status = None
    if match_query or not has_body:
        status = "no_match" if not best else "matched" if best == wanted else "partial"
    return output({
        "query": query,
        "evidence_path": file["path"], "sources": preview,
        "total": total, "returned": len(records), "retrieval_status": status,
        "matched_terms": [term for term in terms if term in best],
        "missing_terms": [term for term in terms if term not in best],
        "truncated": truncated,
    }, file)
