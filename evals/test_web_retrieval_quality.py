"""Offline checks for public web evidence, including the isolated worker pipe."""
from __future__ import annotations

import asyncio
import base64
from contextlib import contextmanager
import importlib
import io
import json
import os
from pathlib import Path
import socket
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

from agents.tool_context import ToolContext
import httpx2

from harness.context import AgentRunContext
from harness.tracing import configure_tracing
from isolation import network
from tools.infrastructure.tool_support.artifacts import load_evidence
from tools.infrastructure.tool_support.context import OperationContext
from tools.infrastructure.tool_support.results import FunctionResult
from tools.infrastructure.tool_support.web import SearchResult, VERIFICATION_ERROR

fetch = importlib.import_module("tools.function_tools.sources.web_fetch")
search = importlib.import_module("tools.function_tools.sources.web_search")
URL = "https://example.org/page"
configure_tracing()


@contextmanager
def local_http(responder):
    client = httpx2.AsyncClient
    addresses = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443))]
    with patch.dict(os.environ, {"AGENT_DISABLE_PROXY": "true"}), \
         patch.object(socket, "getaddrinfo", return_value=addresses), \
         patch.object(httpx2, "AsyncClient", lambda **kw: client(transport=httpx2.MockTransport(responder), **kw)):
        yield


def pipe(tool, body, media="text/html", status=200):
    reply = {"status": status, "headers": {"Content-Type": media}, "body": base64.b64encode(body).decode()}
    module = SimpleNamespace()
    writer = io.BytesIO()
    network.install(module, tool, io.BytesIO(json.dumps(reply).encode() + b"\n"), writer)
    return module, writer


class WebRetrievalTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.run = {"session_dir": directory.name, "workspace_dir": str(self.root / "outputs")}
        self.page_context = OperationContext("web_fetch", self.run)
        self.search_context = OperationContext("web_search", self.run)

    def new_run(self):
        session = SimpleNamespace(session_id="fixture", metadata={"run": self.run})
        return AgentRunContext(session=session, model_key="test", owner_user_id="fixture")

    async def sdk_search(self, context, query):
        args = json.dumps({"query": query, "domains": None, "max_sources": 2})
        wrapper = ToolContext(context=context, tool_name="web_search", tool_call_id=query, tool_arguments=args)
        return json.loads(str(await search.web_search.on_invoke_tool(wrapper, args)))

    async def test_json_evidence_preserved_through_local_and_pipe(self):
        body = '{"heading":"<b>Atlas</b>  &amp; 新", "n":1.23456789123456789}'.encode()
        for media in ("Application/JSON; charset=utf-8", "application/ld+json", "application/vnd.example+json"):
            worker, writer = pipe("web_fetch", body, media)
            for backend in ("local", "isolated"):
                with self.subTest(media=media, backend=backend), (
                    patch.object(fetch, "_fetch", worker._fetch) if backend == "isolated" else
                    local_http(lambda _: httpx2.Response(200, content=body, headers={"Content-Type": media}))
                ):
                    raw = await fetch._operation(url=URL, context=self.page_context, max_chars=200)
                    data = FunctionResult[SearchResult].model_validate(raw).data
                    self.assertEqual(data.query, URL)
                    self.assertIsNone(data.retrieval_status)
                    self.assertFalse(data.truncated)
                    self.assertEqual(data.sources[0].text, body.decode())
                    source, = load_evidence(self.page_context, [data.evidence_path])
                    self.assertEqual(source.text, body.decode())
            self.assertEqual(json.loads(writer.getvalue()), {"network_request": URL})

    async def test_invalid_responses_never_create_evidence(self):
        for media, body, error in (
            ("application/json", b'{"a": 1}' + b" " * 200 + b"oops", "invalid"),
            ("application/json", b'{"bad":NaN}', "invalid"),
            ("application/ld+json", b'"\xff"', "invalid"),
            ("text/html-binary", b"binary", "must be"),
            ("application/jsonp", b"{}", "must be"),
            ("application/octet-stream; name=application/json", b"{}", "must be"),
            ("application/json", b" " * fetch.MAX_RESPONSE_BYTES + b"0", "1.5 MB"),
        ):
            worker, _ = pipe("web_fetch", body, media)
            for backend in ("local", "isolated"):
                with self.subTest(media=media, error=error, backend=backend), (
                    patch.object(fetch, "_fetch", worker._fetch) if backend == "isolated" else
                    local_http(lambda _: httpx2.Response(200, content=body, headers={"Content-Type": media}))
                ), self.assertRaisesRegex(ValueError, error):
                    await fetch._operation(url=URL, context=self.page_context, max_chars=100)
        self.assertFalse(list(self.root.rglob("evidence.json")))

    async def test_local_redirect_revalidates_destination(self):
        requests = []

        def respond(request):
            requests.append(str(request.url))
            return httpx2.Response(302, headers={"Location": "http://127.0.0.1/page"})

        with local_http(respond), self.assertRaisesRegex(ValueError, "Private"):
            await fetch._fetch(URL)
        self.assertEqual(requests, [URL])

    async def test_body_quality_ignores_title_and_hidden_text(self):
        for html, expected, matched in (
            ("<title>Atlas Oregon</title>", "no_match", []),
            ("<title>Atlas</title><script>Oregon</script><div>Atlases</div>", "no_match", []),
            ("<title>Atlas</title><p>Oregon coast</p>", "partial", ["oregon"]),
            ("<title>Coast</title><p>Oregon atlas</p>", "matched", ["atlas", "oregon"]),
        ):
            with self.subTest(html=html), local_http(lambda _: httpx2.Response(200, html=html)):
                raw = await fetch._operation(url=URL, context=self.page_context, query="Atlas Oregon", max_chars=100)
                data = FunctionResult[SearchResult].model_validate(raw).data
                self.assertEqual(data.retrieval_status, expected)
                self.assertEqual(data.matched_terms, matched)
                self.assertEqual(data.missing_terms, [key for key in ("atlas", "oregon") if key not in matched])

    async def test_excerpt_keeps_later_match_and_truncation(self):
        body = "atlas " + "other " * 500 + "Oregon atlas <sample>" + " other" * 100
        with local_http(lambda _: httpx2.Response(200, text=body)):
            raw = await fetch._operation(url=URL, context=self.page_context, query="atlas Oregon", max_chars=100)
        data = FunctionResult[SearchResult].model_validate(raw).data
        self.assertEqual(data.retrieval_status, "matched")
        self.assertTrue(data.truncated)
        source, = load_evidence(self.page_context, [data.evidence_path])
        self.assertLessEqual(len(source.text), 100)
        self.assertIn("Oregon atlas", source.text)

    async def test_provider_empty_result_messages_override_echoed_query(self):
        for message in ('Warning: no All miRNA is found for "Atlas". Please try again.',
                        "No results found for Atlas.", "NO RESULTS FOR Atlas", "Atlas. No match."):
            for query in ("Atlas", None):
                with self.subTest(message=message, query=query), local_http(lambda _: httpx2.Response(200, html=message)):
                    raw = await fetch._operation(url=URL, context=self.page_context, query=query, max_chars=100)
                    self.assertEqual(raw["data"]["retrieval_status"], "no_match")
                    self.assertEqual(raw["data"]["matched_terms"], [])
        with local_http(lambda _: httpx2.Response(200, text="No significant association found for Atlas.")):
            raw = await fetch._operation(url=URL, context=self.page_context, query="Atlas", max_chars=100)
            self.assertEqual(raw["data"]["retrieval_status"], "matched")

    async def test_notice_does_not_discard_other_evidence(self):
        for media, body in (
            ("text/plain", "An Atlas Oregon record. No results found for a different collection."),
            ("text/html", "<p>No results found for Nevada.</p><p>Atlas Oregon</p>"),
            ("application/json", '{"message":"No matches.","results":[{"name":"Atlas Oregon"}]}'),
            ("application/json", '{"title":"Atlas Oregon","notes":"No results found for Nevada."}'),
        ):
            for query, expected in (("Atlas Oregon", "matched"), (None, None)):
                with self.subTest(body=body, query=query), local_http(
                    lambda _: httpx2.Response(200, text=body, headers={"Content-Type": media})
                ):
                    raw = await fetch._operation(url=URL, context=self.page_context, query=query, max_chars=100)
                    self.assertEqual(raw["data"]["retrieval_status"], expected)
                    self.assertIn("Atlas Oregon", raw["data"]["sources"][0]["text"])

    async def test_query_in_provider_notice_is_not_evidence(self):
        with local_http(lambda _: httpx2.Response(200, text="Help. No results found for Atlas. Oregon maps.")):
            raw = await fetch._operation(url=URL, context=self.page_context, query="Atlas Oregon", max_chars=100)
            self.assertEqual(raw["data"]["retrieval_status"], "partial")
            self.assertEqual(raw["data"]["matched_terms"], ["oregon"])
        for payload in ({"query": "Atlas", "message": "No results found."}, {"query": "Atlas", "results": []}):
            for query in ("Atlas", None):
                with self.subTest(query=query, payload=payload), local_http(lambda _: httpx2.Response(200, json=payload)):
                    raw = await fetch._operation(url=URL, context=self.page_context, query=query, max_chars=100)
                    self.assertEqual(raw["data"]["retrieval_status"], "no_match")

    async def test_clipping_cannot_create_a_word_match(self):
        with local_http(lambda _: httpx2.Response(200, text="x" * 94 + " Atlases")):
            raw = await fetch._operation(url=URL, context=self.page_context, query="Atlas", max_chars=100)
            self.assertTrue(raw["data"]["truncated"])
            self.assertEqual(raw["data"]["retrieval_status"], "no_match")

    async def test_search_scores_each_snippet_separately(self):
        def result(i, snippet):
            return (f'<div class="result"><a class="result__a" href="{URL}/{i}">Atlas Oregon</a>'
                    f'<div class="result__snippet">{snippet}</div></div>')

        for snippets, expected in (([], "no_match"), ([""], "no_match"), (["atlas", "Oregon"], "partial"),
                                   (["atlas", "Oregon Atlas"], "matched"),
                                   (["Atlas Oregon challenge-form"], "matched")):
            html = "".join(result(i, snippet) for i, snippet in enumerate(snippets))
            with self.subTest(snippets=snippets), local_http(lambda _: httpx2.Response(200, html=html)):
                raw = await search._operation(query="Atlas Oregon", domains=[], max_sources=2, context=self.search_context)
                data = FunctionResult[SearchResult].model_validate(raw).data
                self.assertEqual(data.retrieval_status, expected)
                self.assertEqual(data.returned, len(snippets))

    async def test_search_unwraps_redirect_once(self):
        target = URL + "/a%2Fb?item=x%26y%3Dz&other=%2B"
        redirect = "//duckduckgo.com/l/?" + urlencode({"uddg": target})
        html = f'<div class="result"><a class="result__a" href="{redirect}">Atlas</a></div>'
        with local_http(lambda _: httpx2.Response(200, html=html)):
            raw = await search._operation(query="Atlas", domains=["example.org"], max_sources=1, context=self.search_context)
            self.assertEqual(raw["data"]["sources"][0]["url"], target)

    async def test_verification_in_local_and_worker_transports(self):
        for status, body in ((202, b""), (200, b'<form id="challenge-form">'), (403, b'<div class="anomaly-modal">')):
            worker, _ = pipe("web_search", body, status=status)
            for request in (search.request, worker.request):
                with self.subTest(status=status, path=request.__name__), \
                     local_http(lambda _: httpx2.Response(status, content=body)), \
                     self.assertRaisesRegex(ValueError, "browser verification"):
                    await request("https://html.duckduckgo.com/html/", {"q": "Atlas"})

    async def test_challenge_stops_simultaneous_and_later_calls_in_one_run(self):
        requests = []

        async def respond(request):
            requests.append(str(request.url))
            await asyncio.sleep(0)
            return httpx2.Response(202 if len(requests) == 1 else 200, html="")

        context = self.new_run()
        with local_http(respond), patch("isolation.isolated_execution", return_value=False):
            results = await asyncio.gather(*(self.sdk_search(context, key) for key in ("atlas", "maps", "coast")))
            results.append(await self.sdk_search(context, "again"))
            self.assertEqual(len(requests), 1)
            for result in results:
                self.assertEqual(result["status"], "error")
                self.assertIn("browser verification", result["error"]["message"])
            self.assertFalse(context.artifacts)
            self.assertEqual((await self.sdk_search(self.new_run(), "atlas"))["status"], "ok")
            self.assertEqual(len(requests), 2)

    async def test_wrapped_worker_error_stops_only_verification_retries(self):
        context = self.new_run()
        with patch.object(search, "invoke", side_effect=[ValueError("HTTP 503"), ValueError("ValueError: " + VERIFICATION_ERROR)]) as invoke:
            first = await self.sdk_search(context, "atlas")
            self.assertIn("503", first["error"]["message"])
            for query in ("maps", "coast"):
                result = await self.sdk_search(context, query)
                self.assertIn("browser verification", result["error"]["message"])
            self.assertEqual(invoke.await_count, 2)


if __name__ == "__main__":
    unittest.main()
