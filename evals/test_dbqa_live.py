"""Exercise the opt-in evaluator with synthetic prompts and no network calls."""

import hashlib
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import ANY, patch

from evals import dbqa_live as live


class DbqaLiveTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.data = self.root / "questions.jsonl"
        manifest = self.root / "manifest.json"
        self.enterContext(patch.object(live, "CASES", manifest))
        self.enterContext(patch.object(live, "DATASET", self.data))
        self.data.write_text(
            "".join(
                json.dumps(
                    {
                        "instance_id": i,
                        "task_name": "lab_bench_dbqa",
                        "prompt": f"Prompt {i}",
                        "answer": "B",
                    }
                )
                + "\n"
                for i in (1, 2)
            ),
            encoding="utf-8",
        )
        manifest.write_text(
            json.dumps(
                {
                    "source_sha256": hashlib.sha256(self.data.read_bytes()).hexdigest(),
                    "categories": {"fixture": [1, 2]},
                    "pilot": [1],
                }
            ),
            encoding="utf-8",
        )

    def test_dry_run_and_pinned_cohorts(self):
        self.assertEqual(
            [r["instance_id"] for r in live.load_cases("pilot").cases], [1]
        )
        self.assertEqual(
            [r["instance_id"] for r in live.load_cases("additional").cases], [2]
        )
        with (
            patch("sys.argv", ["dbqa_live", "--repeats", "2"]),
            patch.object(live, "run") as run,
        ):
            with redirect_stdout(io.StringIO()) as out:
                live.main()
            self.assertIn("Total trials 8", out.getvalue())
            run.assert_not_called()
        self.data.write_text("different", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "pinned"):
            live.load_cases("all")

    async def test_agent_uses_ordinary_runtime_in_a_fresh_session(self):
        with patch("harness.runtime.async_run_agent", autospec=True) as run_agent:
            run_agent.return_value = {
                "status": "ok", "answer": "[ANSWER]B[/ANSWER]",
                "trace": [], "evidence": {"outputs": []},
            }
            for _ in range(2):
                response = await live._agent("Prompt", "fixture-model")
                self.assertEqual(response["answer"], "[ANSWER]B[/ANSWER]")
                run_agent.assert_awaited_with(
                    "Prompt", session_id=ANY, model_key="fixture-model", max_turns=8,
                    event_fn=ANY,
                )
            sessions = {call.kwargs["session_id"] for call in run_agent.await_args_list}
            self.assertEqual(len(sessions), 2)

    async def test_pair_inputs_isolated_and_failures_scored(self):
        args = SimpleNamespace(
            model="fixture",
            output=self.root / "output",
            concurrency=2,
            repeats=2,
            split="all",
        )
        with (
            patch("harness.tracing.configure_tracing"),
            patch("isolation.ensure_available"),
            patch.object(live, "_worker_id", return_value="sha256:fixture"),
            patch("models.config.resolve_model_id", return_value="fixture-model"),
            patch.dict(os.environ, OPENROUTER_API_KEY="fixture-key"),
            patch.object(live, "_base") as base,
            patch.object(live, "_agent") as agent,
            redirect_stdout(io.StringIO()),
        ):
            base.side_effect = lambda *_: dict(
                status="ok", answer="[ANSWER]B[/ANSWER]", tools=[]
            )
            agent.side_effect = RuntimeError("private error message")
            await live.run(args, live.load_cases("all"))
            for arm in (base, agent):
                self.assertEqual(arm.await_count, 4)
                self.assertCountEqual(
                    [call.args for call in arm.await_args_list],
                    [("Prompt 1", "fixture-model"), ("Prompt 2", "fixture-model")] * 2,
                )
                self.assertTrue(all(not call.kwargs for call in arm.await_args_list))
            with self.assertRaises(FileExistsError):
                await live.run(args, live.load_cases("all"))
        rows = (args.output / "runs.jsonl").read_text(encoding="utf-8")
        self.assertEqual(len(rows.splitlines()), 8)
        for private in ("fixture-key", "private error message", "Prompt ", "[ANSWER]"):
            self.assertNotIn(private, rows)
        report = json.loads((args.output / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(report["worker_id"], "sha256:fixture")
        self.assertEqual(report["max_turns"], {"base": 1, "agent": 8})
        self.assertEqual(report["overall"]["paired"]["losses"], 4)
        self.assertEqual(report["pilot"]["conditions"]["agent"]["accuracy"], 0)
        self.assertEqual(report["additional"]["conditions"]["base"]["correct"], 2)

    def test_summary_omits_bodies_and_raw_errors(self):
        result = live._tool_summary(
            {
                "tool": "database_lookup",
                "database": "msigdb",
                "query": "private",
                "error": "network failure in private URL",
                "provenance": {"release": "live", "url": "private"},
                "records": [{"id": "private"}],
            }
        )
        self.assertEqual(result["error"], "network")
        self.assertEqual(result["provenance"], {"release": "live"})
        self.assertNotIn("private", json.dumps(result))
