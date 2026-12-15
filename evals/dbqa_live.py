"""Compare the full agent with a tool-free base model on database metadata QA."""

from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "resource/evaluation/LAB-Bench/lab_bench_test.jsonl"
CASES = Path(__file__).with_name("dbqa_cases.json")


TURN_LIMITS = {"base": 1, "agent": 8}
SHUFFLE_SEED = 412


@dataclass(frozen=True)
class Cohort:
    cases: list[dict]
    source_sha256: str
    manifest_sha256: str


def load_cases(split: str) -> Cohort:
    if split not in {"pilot", "additional", "all"}:
        raise ValueError("Unknown case split.")
    manifest = CASES.read_bytes()
    plan = json.loads(manifest)
    data = DATASET.read_bytes()
    if hashlib.sha256(data).hexdigest() != plan["source_sha256"]:
        raise ValueError("Dataset differs from the pinned LAB-Bench subset.")
    categories = {i: name for name, ids in plan["categories"].items() for i in ids}
    pilot = set(plan["pilot"])
    if not pilot <= categories.keys() or len(categories) != sum(
        map(len, plan["categories"].values())
    ):
        raise ValueError("Invalid case manifest.")
    rows = {}
    for line in data.splitlines():
        item = json.loads(line)
        i = item["instance_id"]
        if i in categories:
            if (
                i in rows
                or item["task_name"] != "lab_bench_dbqa"
                or item["answer"] not in tuple("ABCDE")
            ):
                raise ValueError(f"Ambiguous instance ID {i}")
            rows[i] = dict(
                instance_id=i,
                key=item["answer"],
                prompt=item["prompt"].strip(),
                category=categories[i],
                split="pilot" if i in pilot else "additional",
            )
    if rows.keys() != categories.keys():
        raise ValueError("Missing cases in dataset.")
    cases = [r for r in rows.values() if split in ("all", r["split"])]
    return Cohort(cases, plan["source_sha256"], hashlib.sha256(manifest).hexdigest())


async def _base(prompt, model):
    from agents import Agent, Runner, RunConfig
    from models.openrouter_provider import OpenRouterProvider

    async with OpenRouterProvider() as provider:
        agent = Agent(name="Pipeline2Agent", model=model, tools=[])
        run = Runner.run_streamed(
            agent,
            prompt,
            max_turns=TURN_LIMITS["base"],
            run_config=RunConfig(
                model_provider=provider, trace_include_sensitive_data=False
            ),
        )
        async for _ in run.stream_events():
            pass
        usage = run.context_wrapper.usage
        return dict(
            status="ok",
            answer=run.final_output,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            tools=[],
        )


def _tool_summary(output):
    # Retain only fields needed to audit the route. Avoid copying source bodies or raw errors.
    entry = {
        k: output[k]
        for k in (
            "tool",
            "database",
            "status",
            "retrieval_status",
            "operation",
            "record_count",
            "returned",
        )
        if k in output
    }
    source = output.get("provenance") or {}
    entry["provenance"] = {
        k: source[k]
        for k in ("source", "release", "collection", "upstream_release")
        if k in source
    }
    if output.get("error"):
        error = output["error"].lower()
        labels = {
            "verification": "challenge",
            "limit": "size_limit",
            "timeout": "timeout",
            "exceeds": "size_limit",
            "network": "network",
            "validation": "validation",
        }
        entry["error"] = next((v for k, v in labels.items() if k in error), "other")
    return entry


async def _agent(prompt, model):
    from harness.runtime import async_run_agent

    result = await async_run_agent(
        prompt,
        session_id="dbqa-" + uuid4().hex,
        model_key=model,
        max_turns=TURN_LIMITS["agent"],
        event_fn=lambda *_: None,
    )
    calls = [_tool_summary(o) for o in result["evidence"]["outputs"]]
    responses = [e["data"] for e in result["trace"] if e["event"] == "model_responded"]
    failure = next(
        (
            e["data"].get("error_type")
            for e in result["trace"]
            if e["event"] == "run_failed"
        ),
        None,
    )
    return dict(
        status=result["status"],
        error_type=failure,
        answer=result["answer"],
        tools=calls,
        input_tokens=sum(r["input_tokens"] for r in responses),
        output_tokens=sum(r["output_tokens"] for r in responses),
    )


def _worker_id(image: str) -> str:
    return subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}", image],
        text=True,
        timeout=10,
    ).strip()


async def run(args, cohort: Cohort):
    from .dbqa_metrics import parse_answer, summarize
    from harness.tracing import configure_tracing
    from isolation import ensure_available
    from isolation.policy import IMAGE
    from models.config import resolve_model_id

    configure_tracing()
    image = os.getenv("AGENT_WORKER_IMAGE", IMAGE)
    worker_id = _worker_id(image)
    # Use the same image even if another process updates the local tag.
    os.environ["AGENT_WORKER_IMAGE"] = worker_id
    ensure_available()
    model = resolve_model_id(args.model)
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise RuntimeError("Set OPENROUTER_API_KEY before using --live.")
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    jobs = []
    rng = random.Random(SHUFFLE_SEED)
    for rep in range(1, args.repeats + 1):
        block = [(q, arm, rep) for q in cohort.cases for arm in TURN_LIMITS]
        rng.shuffle(block)
        jobs.extend(block)
    slots = asyncio.Semaphore(args.concurrency)
    rows = []

    async def trial(case, arm, rep):
        async with slots:
            row = {k: v for k, v in case.items() if k != "prompt"}
            row.update(condition=arm, repeat=rep, model=model)
            start = monotonic()
            try:
                # Neither key, case id, category nor split reaches the model.
                response = await (_base if arm == "base" else _agent)(
                    case["prompt"], model
                )
                text = response.pop("answer")
                row.update(
                    response,
                    prediction=parse_answer(text or "")
                    if response["status"] == "ok"
                    else None,
                )
            except Exception as exc:
                row.update(
                    status="error",
                    prediction=None,
                    tools=[],
                    error_type=type(exc).__name__,
                )
            row["seconds"] = round(monotonic() - start, 3)
            rows.append(row)
            with (args.output / "runs.jsonl").open("a", encoding="utf-8") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(
                len(rows),
                "/",
                len(jobs),
                case["instance_id"],
                arm,
                row["status"],
                str(row["prediction"] == row["key"]),
                len(row["tools"]),
                flush=True,
            )

    await asyncio.gather(*(trial(*job) for job in jobs))
    report = {
        "model": model,
        "source_sha256": cohort.source_sha256,
        "manifest_sha256": cohort.manifest_sha256,
        "concurrency": args.concurrency,
        "max_turns": TURN_LIMITS,
        "shuffle_seed": SHUFFLE_SEED,
        "repeats": args.repeats,
        "cohort": args.split,
        "worker": image,
        "worker_id": worker_id,
        "overall": summarize(rows),
    }
    for name in ("pilot", "additional"):
        subset = [r for r in rows if r["split"] == name]
        if subset:
            report[name] = summarize(subset)
    (args.output / "summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gpt-5.6-sol")
    parser.add_argument("--repeats", type=int, default=1, choices=range(1, 11))
    parser.add_argument("--concurrency", type=int, default=2, choices=range(1, 7))
    parser.add_argument(
        "--split", choices=("pilot", "additional", "all"), default="all"
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--live",
        action="store_true",
        help="Make billable model calls and public metadata requests.",
    )
    args = parser.parse_args()
    cohort = load_cases(args.split)
    print(
        "Selected DbQA metadata cases (agent vs base)",
        dict(Counter(c["category"] for c in cohort.cases)),
        "Total trials",
        len(cohort.cases) * 2 * args.repeats,
    )
    if not args.live:
        return
    if not args.output:
        parser.error("--output requires a fresh directory for a live run.")
    # A standalone evaluator should never re-use web accounts, history or user workspaces.
    with TemporaryDirectory(prefix="bioagent-dbqa-") as root:
        os.environ.update(
            AGENT_AUTH_MODE="singleuser",
            AGENT_WORKER_BACKEND="docker",
            AGENT_DIRECT_HTTP="false",
            AGENT_PUBLIC_ORIGIN="",
        )
        for k in (
            "AUTH_DB",
            "SESSION_DB",
            "METADATA_DIR",
            "SESSIONS_DIR",
            "RUN_DB",
            "WEBSITE_DB",
            "KNOWLEDGE_DB",
        ):
            os.environ["AGENT_" + k] = str(Path(root) / k.lower())
        asyncio.run(run(args, cohort))


if __name__ == "__main__":
    main()
