"""Offline SDK approval, restart, isolation, and HTTP regression tests."""
from __future__ import annotations

import asyncio
import importlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents import SQLiteSession
from agents.testing import ModelStep, ScriptedModel, assistant_message, function_call
from openai.types.responses import Response, ResponseCompletedEvent, ResponseCreatedEvent
from openai.types.responses.response_function_shell_tool_call import ResponseFunctionShellToolCall
from harness import runtime
from harness import sandbox
from harness.sessions import SessionMetadataStore
from harness.jobs import RunQueue
from interfaces import api, web

pipeline_module = importlib.import_module("tools.agent_tools.specialist.pipeline.pipeline_shell")
operations_module = importlib.import_module("tools.infrastructure.tool_support.operations")


class _StreamedScriptedModel(ScriptedModel):
    """Force runtime._execute down the production Runner.run_streamed path, including shell calls."""

    async def stream_response(
        self, system_instructions, input, model_settings, tools, output_schema, handoffs, tracing,
        *, previous_response_id, conversation_id, prompt,
    ):
        model_resp = await self.get_response(
            system_instructions, input, model_settings, tools, output_schema, handoffs, tracing,
            previous_response_id=previous_response_id, conversation_id=conversation_id, prompt=prompt,
        )
        base = Response(
            id=model_resp.response_id or "resp_stream_fixture",
            created_at=0.0,
            model="scripted-stream",
            object="response",
            output=[],
            parallel_tool_calls=True,
            tool_choice="auto",
            tools=[],
            status="in_progress",
        )
        yield ResponseCreatedEvent(type="response.created", response=base, sequence_number=0)
        completed = base.model_copy(update={"output": list(model_resp.output), "status": "completed"})
        yield ResponseCompletedEvent(type="response.completed", response=completed, sequence_number=1)


def response(text="Completed."):
    return ModelStep(output=[assistant_message(text)])


def pipeline(call_id="pipeline-1", job_id="a" * 32):
    return ResponseFunctionShellToolCall(
        id=f"item-{call_id}", call_id=call_id, type="shell_call", status="completed",
        action={"commands": [f"agent-pipeline cancel --job-id {job_id}"],
                "timeout_ms": None, "max_output_length": None},
    )


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.store = SessionMetadataStore(self.root / "metadata")
        for attr, value in {
            "STATE_STORE": self.store,
            "SESSION_DB": self.root / "conversation.sqlite3",
        }.items():
            patcher = patch.object(runtime, attr, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(sandbox, "WORKSPACES_DIR", self.root / "sessions")
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.object(pipeline_module, "dispatch", return_value={"status": "ok", "value": "fixture"})
        self.workflow = patcher.start()
        self.addCleanup(patcher.stop)

        async def in_process_calculate(handler, arguments, metadata, name):
            if name == "python_execute":
                return {
                    "status": "ok",
                    "data": {
                        "execution_id": "fixture", "script_path": "script.py", "returncode": 0,
                        "stdout": "", "stderr": "", "stdout_truncated": False, "stderr_truncated": False,
                        "timed_out": False, "duration_ms": 1, "output_paths": [], "missing_outputs": [],
                        "code_sha256": "0" * 64, "summary": "Completed.",
                    },
                    "files": [],
                    "evidence": [],
                    "error": None,
                }
            return handler(context=operations_module.OperationContext(name, metadata), **arguments)

        patcher = patch.object(operations_module, "calculate", side_effect=in_process_calculate)
        patcher.start()
        self.addCleanup(patcher.stop)

    def pause(self, calls=None, session="test", steps=None):
        if steps is None:
            steps = [
                ModelStep(output=[function_call("pipeline_specialist", {"task": "Run the fixture pipeline"}, call_id="specialist")]),
                ModelStep(output=calls or [pipeline()]),
            ]
        result = asyncio.run(runtime.async_run_agent(
            "Run the fixture pipeline", session_id=session,
            model=ScriptedModel(steps),
        ))
        self.assertEqual(result["status"], "pending_approval", result["answer"])
        return result

    def resume(self, pending, approved=True, steps=None):
        return asyncio.run(runtime.async_resume_agent(
            pending["session_id"], approved, pending["approvals"][0]["approval_id"],
            model=ScriptedModel(steps or [response("Specialist finished."), response()]),
        ))

    def test_restart_approval_executes_once_and_preserves_history(self):
        pending = self.pause()
        self.workflow.assert_not_called()
        self.assertEqual(pending["approvals"][0]["tool_name"], "pipeline_shell")
        self.assertEqual(pending["approvals"][0]["arguments"]["commands"][0].split()[0], "agent-pipeline")
        # Recreate the metadata store, context, agents, and model as after restart.
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")
        result = self.resume(pending)
        self.assertEqual(result["status"], "ok", result["answer"])
        self.workflow.assert_called_once()
        self.assertEqual(result["run"]["run_id"], pending["run"]["run_id"])
        metadata = runtime.STATE_STORE.get_session("test").metadata
        self.assertNotIn("pending_run", metadata)
        self.assertEqual(metadata["message_count"], 2)
        sdk_session = SQLiteSession("test", db_path=runtime.SESSION_DB)
        try:
            items = asyncio.run(sdk_session.get_items())
        finally:
            sdk_session.close()
        self.assertEqual(sum(i.get("role") == "user" for i in items), 1)
        self.assertEqual(sum(i.get("type") == "function_call_output" for i in items), 1)
        with self.assertRaises(ValueError):
            self.resume(pending)
        self.workflow.assert_called_once()

    def test_rejection_never_executes_tool(self):
        result = self.resume(self.pause(), approved=False)
        self.assertEqual(result["status"], "ok", result["answer"])
        self.workflow.assert_not_called()

    def test_queue_keeps_original_review_when_approval_is_consumed(self):
        for approved in [True, False]:
            queue = RunQueue(self.root / f"reviews-{approved}.sqlite3")
            review = {"approval_id": "review", "tool_name": "pipeline_shell",
                      "arguments": {"commands": ["agent-pipeline run --plan-id fixture"]},
                      "plan": {"pipeline_name": "metagenomic_read_quality_control"}}
            with patch.object(queue, "dispatch"):
                run = queue.enqueue("Run quality control", "review-session", "fixture", 5)
                queue.update(run["run_id"], "pending_approval", result={"approvals": [review]})
                resumed = queue.resume("review-session", approved, "review")
                self.assertIsNone(resumed["result"])
                restored = RunQueue(queue.path)
                events = [event["payload"] for event in restored.events(run["run_id"])
                          if event["event"] == "approval_decision"]
                self.assertEqual(events, [{**review, "approved": approved}])
                self.assertIsNone(queue.resume("review-session", approved, "review"))

    def test_reviewed_plan_survives_progress_and_later_turn(self):
        pending = self.pause(steps=[ModelStep(output=[
            assistant_message("I will prepare the requested operation."),
            function_call("pipeline_specialist", {"task": "Run the fixture pipeline"}, call_id="specialist"),
        ]), ModelStep(output=[pipeline()])])
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")
        restored = api.list_session_messages("test")["pending_approval"]
        self.assertEqual(restored["approvals"], pending["approvals"])
        done = self.resume(pending)
        runtime.run_agent("Thanks", session_id="test", model=ScriptedModel([response("You're welcome.")]))
        # A later turn clears the last_approval fallback. The reviewed plan
        # must remain attached to its original result, not to the latest reply.
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")
        messages = api.list_session_messages("test")["messages"]
        completed = next(m for m in messages if m["text"] == done["answer"])
        self.assertEqual(completed.get("result"), done)
        self.assertNotIn("approval_decision", (messages[-1].get("result") or {}))

    def test_wrong_stale_and_cross_session_ids_do_not_consume_state(self):
        pending = self.pause()
        token = pending["approvals"][0]["approval_id"]
        for session, approved, approval_id in [("test", True, "wrong"), ("other", True, token), ("test", "false", token)]:
            with self.assertRaises(ValueError):
                asyncio.run(runtime.async_resume_agent(session, approved, approval_id, model=ScriptedModel()))
        with self.assertRaises(ValueError):
            asyncio.run(runtime.async_run_agent("New request", session_id="test", model=ScriptedModel()))
        self.assertIn("pending_run", self.store.get_session("test").metadata)
        self.workflow.assert_not_called()
        self.assertEqual(self.resume(pending)["status"], "ok")

    def test_multiple_nested_calls_require_each_approval_and_execute_once(self):
        calls = [pipeline("one"), pipeline("two", "b" * 32)]
        first = self.pause(calls)
        self.assertEqual(len(first["approvals"]), 2)
        second = self.resume(first, steps=[])
        self.assertEqual(second["status"], "pending_approval", second["answer"])
        self.assertEqual(len(second["approvals"]), 1)
        self.workflow.assert_not_called()
        done = self.resume(second)
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertCountEqual([call.args[1] for call in self.workflow.call_args_list],
                              [call.action.commands[0] for call in calls])

    def test_nested_specialist_approval_restores_shared_context(self):
        pending = self.pause(steps=[
            ModelStep(output=[function_call("pipeline_specialist", {"task": "Run the fixture pipeline"}, call_id="specialist")]),
            ModelStep(output=[pipeline()]),
        ])
        done = self.resume(pending, steps=[response("Specialist finished."), response("Root finished.")])
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertEqual(done["answer"], "Root finished.")
        self.workflow.assert_called_once()
        self.assertTrue(any(e["event"] == "approval_decision" for e in done["trace"]))
        self.assertIn("pipeline_shell", done["evidence"]["tools"])

    def test_multiturn_root_tool_then_nested_specialist_approval_resumes(self):
        """Regression for session_02: root tool turn before nested specialist approval."""
        steps = [
            ModelStep(output=[function_call("workspace_search", {"query": "sample_01"}, call_id="root-search")]),
            ModelStep(output=[function_call("pipeline_specialist", {"task": "Run the fixture pipeline"}, call_id="specialist-1")]),
            ModelStep(output=[ResponseFunctionShellToolCall(
                id="item-list-1", call_id="list-1", type="shell_call", status="completed",
                action={"commands": ["agent-pipeline list"], "timeout_ms": None, "max_output_length": None},
            )]),
            ModelStep(output=[pipeline("cancel-1")]),
        ]
        pending = self.pause(session="multiturn", steps=steps)
        # Round-trip through JSON disk persistence just like /approve_async.
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")
        saved = runtime.STATE_STORE.get_session("multiturn").metadata["pending_run"]
        self.assertEqual(saved.get("response_start"), 2)
        done = self.resume(
            pending,
            steps=[response("Specialist stage 1 finished."), response("Stage 1 completed.")],
        )
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertEqual(done["answer"], "Stage 1 completed.")
        self.assertTrue(any(
            e["event"] == "guardrail_completed" and (e.get("data") or {}).get("guardrail") == "output"
            for e in done["trace"]
        ))

    def test_multiturn_nested_specialist_resumes_without_saved_response_start_hint(self):
        """Fallback relinking also works for already-persisted checkpoints lacking response_start."""
        steps = [
            ModelStep(output=[function_call("workspace_search", {"query": "sample_01"}, call_id="root-search-legacy")]),
            ModelStep(output=[function_call("pipeline_specialist", {"task": "Run the fixture pipeline"}, call_id="specialist-legacy")]),
            ModelStep(output=[pipeline("cancel-legacy")]),
        ]
        pending = self.pause(session="legacy-multiturn", steps=steps)
        session = runtime.STATE_STORE.get_session("legacy-multiturn")
        session.metadata["pending_run"].pop("response_start", None)
        runtime.STATE_STORE.save(session)
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")
        done = self.resume(
            pending,
            steps=[response("Specialist finished."), response("Legacy resume succeeded.")],
        )
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertEqual(done["answer"], "Legacy resume succeeded.")

    def test_streamed_multiturn_chained_root_and_nested_approvals_resume(self):
        """Verify Runner.run_streamed across root tool -> nested approval -> root approval -> nested approval."""
        events = []
        stage1_steps = [
            ModelStep(output=[function_call("workspace_search", {"query": "sample_01"}, call_id="s-search")]),
            ModelStep(output=[function_call("pipeline_specialist", {"task": "Stage 1"}, call_id="s-spec-1")]),
            ModelStep(output=[pipeline("s-pipe-1")]),
        ]
        first_pause = asyncio.run(runtime.async_run_agent(
            "Run multi-stage workflow", session_id="streamed-multi",
            model=_StreamedScriptedModel(stage1_steps),
            event_fn=lambda name, payload: events.append((name, payload)),
        ))
        self.assertEqual(first_pause["status"], "pending_approval", first_pause["answer"])
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")

        second_pause = asyncio.run(runtime.async_resume_agent(
            "streamed-multi", True, first_pause["approvals"][0]["approval_id"],
            model=_StreamedScriptedModel([
                response("Stage 1 done."),
                ModelStep(output=[function_call(
                    "python_execute",
                    {"code": "x = 1", "input_paths": [], "output_paths": [], "timeout_seconds": 5},
                    call_id="s-py-1",
                )]),
            ]),
            event_fn=lambda name, payload: events.append((name, payload)),
        ))
        self.assertEqual(second_pause["status"], "pending_approval", second_pause["answer"])
        self.assertEqual(second_pause["approvals"][0]["tool_name"], "python_execute")
        self.assertNotIn("python_execute", second_pause["evidence"]["tools"])
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")

        third_pause = asyncio.run(runtime.async_resume_agent(
            "streamed-multi", True, second_pause["approvals"][0]["approval_id"],
            model=_StreamedScriptedModel([
                ModelStep(output=[function_call("pipeline_specialist", {"task": "Stage 2"}, call_id="s-spec-2")]),
                ModelStep(output=[pipeline("s-pipe-2", "c" * 32)]),
            ]),
            event_fn=lambda name, payload: events.append((name, payload)),
        ))
        self.assertEqual(third_pause["status"], "pending_approval", third_pause["answer"])
        self.assertEqual(third_pause["approvals"][0]["tool_name"], "pipeline_shell")
        self.assertIn("python_execute", third_pause["evidence"]["tools"])
        runtime.STATE_STORE = SessionMetadataStore(self.root / "metadata")

        done = asyncio.run(runtime.async_resume_agent(
            "streamed-multi", True, third_pause["approvals"][0]["approval_id"],
            model=_StreamedScriptedModel([
                response("Stage 2 done."),
                response("All stages completed."),
            ]),
            event_fn=lambda name, payload: events.append((name, payload)),
        ))
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertEqual(done["answer"], "All stages completed.")
        self.assertTrue(len(events) > 0)

    def test_saved_root_approval_resumes_without_exposing_shell_to_model(self):
        current_builder = runtime.create_agent

        def previous_agent(*args, **kwargs):
            agent = current_builder(*args, **kwargs)
            agent.tools.append(pipeline_module.pipeline_shell)
            return agent

        with patch.object(runtime, "create_agent", side_effect=previous_agent):
            pending = self.pause(steps=[ModelStep(output=[pipeline()])])
        self.assertEqual(pending["approvals"][0]["agent"], "Pipeline2Agent")
        self.workflow.assert_not_called()

        def completed(call):
            self.assertNotIn("pipeline_shell", {tool.name for tool in call.tools})
            return [assistant_message("Cancellation completed.")]

        done = self.resume(pending, steps=[ModelStep.respond(completed)])
        self.assertEqual(done["status"], "ok", done["answer"])
        self.assertEqual(done["answer"], "Cancellation completed.")
        self.workflow.assert_called_once()

    def test_http_requires_explicit_boolean_and_can_reject(self):
        pending = self.pause()
        server = ThreadingHTTPServer(("127.0.0.1", 0), web.AgentRequestHandler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)
        opener = build_opener(ProxyHandler({}))
        url = f"http://127.0.0.1:{server.server_port}/approve"
        def post(payload):
            req = Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
            with opener.open(req, timeout=10) as resp:
                return json.load(resp)
        payload = {"session_id": "test", "approval_id": pending["approvals"][0]["approval_id"]}
        for bad in [payload, {**payload, "approved": "false"}]:
            with self.assertRaises(HTTPError) as failure:
                post(bad)
            self.assertEqual(failure.exception.code, 400)
        def handler(session_id, approved, approval_id, **kwargs):
            model = ScriptedModel([response("Specialist finished."), response()])
            return asyncio.run(runtime.async_resume_agent(session_id, approved, approval_id, model=model))
        with patch.object(web, "handle_approval", side_effect=handler):
            result = post({**payload, "approved": False})
        self.assertEqual(result["status"], "ok")
        self.workflow.assert_not_called()


if __name__ == "__main__":
    unittest.main()
