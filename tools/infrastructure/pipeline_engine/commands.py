"""An allowlisted shell command language. Never evaluate model text in Bash."""
from __future__ import annotations

import argparse
import json
import shlex

WORKFLOW_OPERATIONS = {"workflow-plan", "workflow-run", "workflow-status", "workflow-list", "workflow-cancel"}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def parse_command(command: str) -> argparse.Namespace:
    if len(command) > 32000 or any(c in command for c in "\n\r\x00"):
        raise ValueError("Expected one bounded agent-pipeline command.")
    tokens = shlex.split(command)
    if not tokens or tokens[0] != "agent-pipeline":
        raise ValueError("Only agent-pipeline commands are supported.")
    parser = Parser(prog="agent-pipeline", add_help=False, allow_abbrev=False)
    subs = parser.add_subparsers(dest="operation", required=True, parser_class=Parser)
    catalog = subs.add_parser("catalog", add_help=False, allow_abbrev=False)
    catalog.add_argument("--pipeline")
    catalog.add_argument("--offset", type=int, default=0)
    catalog.add_argument("--limit", type=int, default=8)
    for name in ("files", "jobs"):
        subs.add_parser(name, add_help=False, allow_abbrev=False)
    example = subs.add_parser("example", add_help=False, allow_abbrev=False)
    example.add_argument("--pipeline", default="template_shell")
    imp = subs.add_parser("import", add_help=False, allow_abbrev=False)
    imp.add_argument("--artifact", required=True)
    plan = subs.add_parser("plan", add_help=False, allow_abbrev=False)
    plan.add_argument("--pipeline", required=True)
    plan.add_argument("--input", action="append", default=[])
    plan.add_argument("--param", action="append", default=[])
    plan.add_argument("--cores", type=int, default=1)
    plan.add_argument("--timeout", type=int)
    plan.add_argument("--dry-run", action="store_true")
    run = subs.add_parser("run", add_help=False, allow_abbrev=False)
    run.add_argument("--plan-id", required=True)
    for name in ("status", "wait", "results", "cancel"):
        sub = subs.add_parser(name, add_help=False, allow_abbrev=False)
        sub.add_argument("--job-id", required=True)
        if name == "wait":
            sub.add_argument("--seconds", type=float, default=5)
        if name == "results":
            sub.add_argument("--max-table-rows", type=int, default=10)
    workflow = subs.add_parser("workflow-plan", add_help=False, allow_abbrev=False)
    workflow.add_argument("--steps", type=json.loads, required=True)
    subs.add_parser("workflow-list", add_help=False, allow_abbrev=False)
    for name in ("workflow-run", "workflow-status", "workflow-cancel"):
        sub = subs.add_parser(name, add_help=False, allow_abbrev=False)
        sub.add_argument("--workflow-id", required=True)
    return parser.parse_args(tokens[1:])


def mapping(items: list[str], *, decode: bool = False) -> dict:
    result = {}
    for item in items:
        key, separator, value = item.partition("=")
        if not separator or not key or not value or key in result:
            raise ValueError("Use each input/parameter once as NAME=VALUE.")
        if decode:
            try:
                value = json.loads(value)
            except ValueError:
                pass
        result[key] = value
    return result


def dispatch(root, command: str) -> dict:
    from . import service
    args = parse_command(command)
    if args.operation in WORKFLOW_OPERATIONS:
        raise ValueError("Workflow commands require an owned agent session.")
    if args.operation == "catalog":
        return service.catalog_page(service.catalog(compact=True), args.pipeline, args.offset, args.limit)
    if args.operation == "files":
        return {"files": service.files(root)}
    if args.operation == "example":
        return service.stage_example(root, args.pipeline)
    if args.operation == "import":
        from .store import confined
        target = confined(root, args.artifact)
        if not target.is_file():
            raise FileNotFoundError(f"Artifact not found: {args.artifact}")
        rel = target.relative_to(root).as_posix()
        return {"status": "ok", "file": {"path": rel, "workspace_path": rel, "name": target.name, "size": target.stat().st_size}}
    if args.operation == "plan":
        return service.plan(root, args.pipeline, mapping(args.input, decode=True), mapping(args.param, decode=True), args.cores, args.timeout, args.dry_run)
    if args.operation == "run":
        return service.start(root, args.plan_id)
    if args.operation == "jobs":
        return {"jobs": [service.status(root, job["job_id"]) for job in service.JobStore(root).list()]}
    if args.operation == "status":
        return service.status(root, args.job_id)
    if args.operation == "wait":
        return service.wait(root, args.job_id, args.seconds)
    if args.operation == "cancel":
        return service.cancel(root, args.job_id)
    return service.results(root, args.job_id, args.max_table_rows)
