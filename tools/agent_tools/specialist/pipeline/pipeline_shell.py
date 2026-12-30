"""The pipeline specialist's allowlisted ShellTool commands and approvals."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

from agents import ShellTool
from agents.tool import ShellCommandRequest, ShellCommandOutput, ShellResult, ShellCallOutcome

from tools.infrastructure.pipeline_engine.commands import WORKFLOW_OPERATIONS, dispatch, parse_command
from tools.infrastructure.pipeline_engine.store import JobStore

PIPELINE_INSTRUCTIONS = """
Use pipeline_shell (the SDK local shell tool) for pipeline operations. Its only
command is agent-pipeline; Bash expressions, arbitrary commands, and redirects
are not supported. Issue ONE command per call. Shell action timeout_ms is in
milliseconds; --timeout is the pipeline deadline in seconds.
Pipeline catalog entries declare a container boundary and own their workflow
dependencies. Do not suggest installing pipeline dependencies into the agent
environment.

Commands:
- agent-pipeline catalog [--offset N] [--limit N] : discover pages of pipeline
  names, descriptions, use cases, limitations, inputs, parameters, and outputs.
  Offset is nonnegative and limit is between 1 and 32.
  Follow next_offset until all relevant pipelines have been discovered. A
  pipeline missing from one page may appear on a later page.
- agent-pipeline catalog --pipeline NAME : inspect one named pipeline's full
  catalog entry, including its declared input slots, output names and parameters.
- agent-pipeline files : discover session workspace-relative input paths.
- agent-pipeline example --pipeline template_shell : stage bundled internal
  demonstration data, only when the user requested a demonstration/example.
- agent-pipeline plan --pipeline NAME --input SLOT=WORKSPACE_PATH
  [--input OTHER_SLOT=PATH] [--param NAME=JSON_OR_TEXT] [--cores N]
  [--timeout SECONDS] [--dry-run]. Quote tokens containing spaces. For array inputs,
  pass a JSON array, e.g. --input 'reads=["uploads/a.fa","uploads/b.fa"]'.
- agent-pipeline run --plan-id ID : start the exact saved plan (SDK approval).
- agent-pipeline jobs : list previous jobs in this session.
- agent-pipeline status --job-id ID : status and log paths.
- agent-pipeline wait --job-id ID --seconds 5 : bounded wait, at most 30 seconds.
- agent-pipeline results --job-id ID [--max-table-rows 10] : verified outputs,
  metrics, table previews, and a ZIP bundle, without rerunning.
- agent-pipeline import --artifact pipeline-artifacts/JOB_ID/INDEX/NAME : copy
  one completed remote pipeline artifact into the local session workspace and
  return its local uploads/... path so workspace/table/python tools can read it.
- agent-pipeline cancel --job-id ID : stop the local process group (SDK approval).
- agent-pipeline workflow-plan --steps 'JSON_ARRAY' : save a multi-pipeline
  graph. Each step has an id, pipeline, and inputs mapping, with optional
  params, cores, timeout, and depends_on (a list of prerequisite step IDs).
  An input is a workspace file path, an output reference, or a list of these
  for an array slot. Example binding:
  {"inputs":{"input":{"step":"prepare","output":"clean_file"}}}.
  Use the output name declared in the catalog, not an anticipated file path.
- agent-pipeline workflow-run --workflow-id ID : request SDK approval for the
  saved graph. Execution starts after approval; the scheduler handles submissions
  and output handoffs.
- agent-pipeline workflow-list : list saved workflows for this session.
- agent-pipeline workflow-status --workflow-id ID : get step states and
  verified outputs, including why a step was blocked.
- agent-pipeline workflow-cancel --workflow-id ID : cancel waiting steps and
  stop active jobs (SDK approval).

For growth, the named pipeline selects metagenome (CoPTR) or metatranscriptome
(mTRAc). Before planning require exactly one user-selected assembly_accession
parameter or assembly_fasta upload. With reads alone, ask the main agent to
offer Species, Taxid or Upload FASTA and look up the MSCAN reference. Never
infer an accession or substitute a default, a species name or a Taxid for it.

When a catalog input declares max_records (for example max_records: 1 on
traceback_covid19) or plan validation rejects a multi-sequence FASTA, do NOT
submit it. Tell the main agent the exact sequence-count limit and ask it to
inform the user, list the FASTA sequence IDs, and offer either to run one
selected sequence or to split the multi-FASTA into single-sequence files first.

Inspect catalog and session files, reuse known paths, then plan. Choose a
pipeline by its display name, description, use_when, avoid_when, inputs, and
limitations. Treat entries marked visibility=internal as demonstrations and
select them only when the user asks for a demo or runtime test. Resolve missing
inputs or parameters before run. Use the returned plan ID; never invent an ID.
To request execution approval, call run or workflow-run with the saved ID. The
SDK opens the plan review and pauses before execution — nothing executes until
the user clicks Approve. When the user asks to approve or pause before running,
ALWAYS make the `agent-pipeline run --plan-id ID` or `agent-pipeline workflow-run --workflow-id ID`
tool call immediately after planning so the chat displays interactive Approve/Reject
controls; NEVER ask the user in plain text to type a follow-up reply to approve.
When one pipeline requires another pipeline's output or successful completion,
call autograph_specialist to design the graph. Copy its ready steps into
workflow-plan and ALWAYS request interactive approval with workflow-run right away. Include its reason and
input_reasons fields in the saved plan. Put all dependent steps in the same graph.
Use a step/output reference for data handoffs and depends_on for completion-only
prerequisites. Do not create standalone plans or run downstream jobs yourself.
After starting a workflow, return its ID and current status to the main agent.
The runtime monitors the graph and supplies terminal results to the main agent.
Do not modify job state or pipeline definitions through filesystem tools.
Use inputs provided by the main agent or already present in the session. If a
required file is missing, tell the main agent what it needs to retrieve or ask
for. Use example files only when the user requested examples.
After starting a job, perform at most one short status or wait check. Return
the job ID and its actual status to the main agent. The runtime monitors active
jobs without consuming model turns and supplies verified terminal results to the
main agent for its final answer.
On later requests inspect existing jobs. Never rerun to review outputs. Do not
automatically retry failed/interrupted jobs. Preserve logs and explain failures.

Usage examples:
1. "List the available pipelines" -> catalog.
2. "Run the shell metadata template and summarize it" -> example, plan,
   approval, run, wait, and results.
3. "Run the shell metadata template with my uploaded reads.fastq and metadata.tsv" ->
   files, explicit slot inputs, plan, approval, run, wait, and results.
"""


def workspace(context) -> Path:
    """Return the active SDK sandbox root for this pipeline invocation.

    The session identity is application-owned; the model cannot supply a
    workspace override.  The fallback keeps direct operator tests usable, while
    normal Runner calls must agree with the SDK sandbox manifest.
    """
    sandbox_session = getattr(context, "sandbox_session", None)
    if sandbox_session is None:
        session_dir = str(getattr(context, "run", {}).get("session_dir") or "").strip()
        if not session_dir:
            raise ValueError("Pipeline workspace is unavailable.")
        return Path(session_dir).resolve()
    manifest_root = Path(sandbox_session.state.manifest.root).resolve()
    session_dir = str(getattr(context, "run", {}).get("session_dir") or "").strip()
    if session_dir and manifest_root != Path(session_dir).resolve():
        raise ValueError("Pipeline workspace does not match the active SDK sandbox.")
    return manifest_root


async def needs_approval(ctx, action, call_id) -> bool:
    if len(action.commands) != 1:
        return False  # Executor rejects invalid calls without asking for approval.
    try:
        args = parse_command(action.commands[0])
    except ValueError:
        return False
    if args.operation == "run":
        # Ensure there is a concrete plan for the approval UI to display.
        try:
            from isolation import isolated_execution
            if isolated_execution():
                from tools.infrastructure.pipeline_engine.broker import get_plan
                plan = get_plan(workspace(ctx.context), args.plan_id, access=ctx.context.execution_access)
            else:
                plan = JobStore(workspace(ctx.context)).get(args.plan_id)
            if plan.get("plan", {}).get("dry_run"):
                return False
        except ValueError:
            return False
    return args.operation in {"run", "cancel", "workflow-run", "workflow-cancel"}


async def execute_local_pipeline_command(request: ShellCommandRequest) -> ShellResult:
    from isolation import isolated_execution
    context = request.ctx_wrapper.context
    commands = request.data.action.commands
    command = commands[0] if len(commands) == 1 else ""
    cancelled = False
    try:
        if len(commands) != 1:
            raise ValueError("Send exactly one agent-pipeline command per shell call.")
        args = parse_command(command)
        # Bounded wait is capped by the shell action budget as well as its own flag.
        timeout = request.data.action.timeout_ms
        if args.operation == "wait" and timeout and args.seconds * 1000 > timeout:
            raise ValueError("--seconds exceeds the shell action timeout_ms budget.")
        if args.operation in WORKFLOW_OPERATIONS:
            from tools.infrastructure.pipeline_engine.workflow import dispatch as executor
            operation = asyncio.to_thread(executor, workspace(context), args, access=context.execution_access,
                                          isolated=isolated_execution())
        elif isolated_execution():
            from tools.infrastructure.pipeline_engine.broker import dispatch as executor
            operation = asyncio.to_thread(executor, workspace(context), command, access=context.execution_access)
        else:
            operation = asyncio.to_thread(dispatch, workspace(context), command)
        if args.operation in {"run", "workflow-run"}:
            # A submitted remote job must be recorded before Stop can cancel it.
            task = asyncio.create_task(operation)
            try:
                value = await asyncio.shield(task)
            except asyncio.CancelledError:
                cancelled = True
                value = await task
        else:
            value = await operation
        value.setdefault("status", "ok")
        code = 1 if value["status"] == "error" else 0
    except Exception as exc:
        value = {"status": "error", "error": str(exc), "error_type": type(exc).__name__}
        code = 1
    value = context.public(value)
    record = {"tool": "pipeline_shell", "arguments": {"command": command}, "result": value,
              "tool_calls": [{"tool": "pipeline_shell", "arguments": {"command": command}, "result": value,
                              "status": "error" if code else "ok", "error": value.get("error")}]}
    context.tool_results.append(record)
    context.record("pipeline_command_finished", command=command, status=value["status"])
    if cancelled:
        raise asyncio.CancelledError
    if context.sandbox_session is not None:
        from tools.infrastructure.workspace.sdk import list_files
        context.files = await list_files(context.sandbox_session)
    return ShellResult(output=[ShellCommandOutput(command=command, stdout=json.dumps(value),
        outcome=ShellCallOutcome(type="exit", exit_code=code))], max_output_length=32000)


pipeline_shell = ShellTool(name="pipeline_shell", executor=execute_local_pipeline_command,
                           needs_approval=needs_approval, environment={"type": "local"})
