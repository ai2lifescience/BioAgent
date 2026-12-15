"""Exercise public metadata lookup and ordinary work in the same SDK run."""
import asyncio
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agents.testing import ModelStep, ScriptedModel, assistant_message, function_call

from harness import runtime, sandbox
from harness.agent import create_agent
from harness.sessions import SessionMetadataStore
from tools.capabilities import describe
from tools.function_tools import database_lookup
from tools.infrastructure.tool_support.context import OperationContext


def lookup_step(index=0):
    return ModelStep(output=[function_call("database_lookup", {
        "database": "msigdb", "query": f"DEMO_{index}", "candidates": ["Sample"],
    }, call_id=f"lookup-{index}")])


class DatabaseQATests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {
            "AGENT_WORKER_BACKEND": "local", "AGENT_AUTH_MODE": "singleuser",
            "AGENT_DIRECT_HTTP": "false", "AGENT_PUBLIC_ORIGIN": "", "OPENROUTER_API_KEY": "",
            "AGENT_SESSIONS_DIR": str(root / "workspaces"),
        }))
        self.enterContext(patch.object(runtime, "STATE_STORE", SessionMetadataStore(root / "metadata")))
        self.enterContext(patch.object(runtime, "SESSION_DB", root / "history.sqlite3"))
        self.enterContext(patch.object(sandbox, "WORKSPACES_DIR", root / "workspaces"))

        async def calculate(handler, arguments, metadata, name):
            return handler(context=OperationContext(name, metadata), **arguments)

        self.enterContext(patch("tools.infrastructure.tool_support.operations.calculate", calculate))
        self.enterContext(patch("requests.sessions.Session.request", side_effect=AssertionError("Unexpected HTTP")))
        self.source = self.enterContext(patch(
            "tools.infrastructure.providers.database.adapters.msigdb._read",
            side_effect=lambda url: {Path(url).stem: {"collection": "C6", "geneSymbols": ["Sample"]}},
        ))

    def test_single_catalog_includes_retrieval_and_general_tools(self):
        required = {
            "database_lookup", "pubmed_search", "web_search", "web_fetch", "evidence_retrieve",
            "table_profile", "report_write", "coding_specialist", "research_specialist", "pipeline_specialist",
        }
        for backend in ("local", "docker"):
            with self.subTest(backend=backend), patch.dict(os.environ, AGENT_WORKER_BACKEND=backend), \
                    patch("isolation.supervisor.ensure_available"):
                agent = create_agent("unused")
                names = [tool.name for tool in agent.tools]
                self.assertTrue(required.issubset(names))
                self.assertEqual(len(names), len(set(names)))
                self.assertEqual(set(names), set(describe([])["tools"]))
                self.assertEqual(bool(agent.capabilities), backend == "local")

    def test_lookup_then_write_report_after_four_tool_rounds(self):
        model = ScriptedModel([
            *(lookup_step(i) for i in range(4)),
            ModelStep(output=[function_call("report_write", {
                "title": "Summary", "markdown": "Sample appeared in all four sets.",
            }, call_id="save")]),
            ModelStep(output=[assistant_message("Saved.")]),
        ])
        result = runtime.run_agent("Check four public sets and save a report.", model=model, max_turns=6)
        self.assertEqual(result["status"], "ok", result["answer"])
        self.assertEqual(self.source.call_count, 4)
        outputs = result["evidence"]["outputs"]
        self.assertEqual([o["retrieval_status"] for o in outputs[:-1]], ["matched"] * 4)
        self.assertEqual(outputs[-1]["tool"], "report_write")
        path = sandbox.session_root(result["session_id"]) / outputs[-1]["report_path"]
        self.assertEqual(path.read_text(), "Sample appeared in all four sets.")
        self.assertTrue(any(e["event"] == "guardrail_completed" for e in result["trace"]))
        for call in model.calls:
            self.assertIn("retrieval_status", call.system_instructions)
            self.assertTrue({"database_lookup", "report_write", "pipeline_specialist"}.issubset(
                {tool.name for tool in call.tools}
            ))
        model.assert_complete()

    def test_declined_lookup_stays_declined_on_resume(self):
        with patch.object(database_lookup, "needs_approval", True):
            pending = runtime.run_agent("Check the fixture.", model=ScriptedModel([lookup_step()]))
            self.assertEqual(pending["status"], "pending_approval", pending["answer"])
            model = ScriptedModel([ModelStep(output=[assistant_message("Lookup declined.")])])
            done = asyncio.run(runtime.async_resume_agent(
                pending["session_id"], False, pending["approvals"][0]["approval_id"], model=model,
            ))
        self.assertEqual(done["status"], "ok", done["answer"])
        self.source.assert_not_called()
        self.assertIn("pipeline_specialist", {tool.name for tool in model.first_call.tools})

    def test_input_guardrail_still_applies_to_database_questions(self):
        model = ScriptedModel()
        with patch("harness.guardrails.SENSITIVE", re.compile("blocked-fixture")):
            result = runtime.run_agent("Look up blocked-fixture.", model=model)
        self.assertEqual(result["status"], "blocked")
        self.assertFalse(model.calls)
        self.source.assert_not_called()


if __name__ == "__main__":
    unittest.main()
