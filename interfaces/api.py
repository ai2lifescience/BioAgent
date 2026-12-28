"""Programmatic API interface for Pipeline2Agent."""

from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any, Callable
from uuid import uuid4

from agents import SQLiteSession

from harness import runtime
from harness.runtime import delete_session, list_sessions, resume_agent, run_agent, update_session  # noqa: F401
from harness.sandbox import delete_file, list_files, open_workspace, read_file, upload_file
from harness.sessions import _has_renderable_result
from models.config import DEFAULT_AGENT_MODEL_KEY, DEFAULT_MAX_TURNS
from harness.jobs import get_queue, result_status
from tools.infrastructure.knowledge import KnowledgeService
from tools.infrastructure.workspace.public import public_payload
from isolation import require_execution_policy


def require_session_access(session_id: str) -> None:
    runtime.STATE_STORE.ownership.require(str(session_id or "").strip())


def create_session() -> dict[str, str]:
    with runtime.STATE_STORE.locked_session(None) as (session, _):
        return {"session_id": session.session_id}


def enqueue_request(
    request: str,
    session_id: str | None = None,
    model_key: str = DEFAULT_AGENT_MODEL_KEY,
    max_turns: int = DEFAULT_MAX_TURNS,
    website: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Queue a durable model run and return its stable run identifier."""
    identifier = str(session_id or "").strip() or str(uuid4())
    # Create/validate the session before starting a worker. This makes a run
    # submitted without a browser-generated session ID addressable immediately
    # and prevents invalid IDs from leaving orphaned queue rows.
    turns = max(1, min(int(max_turns), max(20, DEFAULT_MAX_TURNS)))
    with runtime.STATE_STORE.locked_session(identifier, request) as (session, _):
        require_execution_policy()
        if session.metadata.get("pending_run"):
            raise ValueError("Resolve the pending tool approval before sending another request.")
        binding = None
        if website is not None:
            from web_bridge import get_bridge
            binding = get_bridge().binding_for_run(
                str(website.get("binding_id", "")), str(website.get("token", "")), identifier
            )
        job = get_queue().enqueue(request, identifier, model_key, turns)
        # The worker waits for this session lock. Only change its binding after
        # enqueue succeeds, so a rejected duplicate cannot alter active work.
        if binding:
            session.metadata["website_binding"] = binding
            from web_bridge import record_run
            record_run(job['run_id'], identifier, binding)
        else:
            session.metadata.pop("website_binding", None)
        session.metadata["last_run_id"] = job["run_id"]
        return job


def enqueue_approval(session_id: str, approved: bool, approval_id: str) -> dict[str, Any] | None:
    """Resume a web job in a detached worker, retaining its existing run ID."""
    require_session_access(session_id)
    require_execution_policy()
    return get_queue().resume(session_id, approved, approval_id)


def get_run(run_id: str) -> dict[str, Any]:
    job = get_queue().get(str(run_id or "").strip())
    require_session_access(job["session_id"])
    return job


def cancel_run(run_id: str) -> dict[str, Any]:
    get_run(run_id)  # Require both run ownership and active session access.
    return get_queue().cancel(run_id)


def get_run_events(run_id: str, after: int = -1) -> list[dict[str, Any]]:
    get_run(run_id)
    return get_queue().events(str(run_id or "").strip(), int(after))


def get_knowledge_job(job_id: str, session_id: str) -> dict[str, Any]:
    """Return one session-owned durable knowledge job."""
    require_session_access(session_id)
    return KnowledgeService().get_job(str(job_id or "").strip(), session_id=str(session_id or "").strip())


def get_knowledge_job_events(job_id: str, session_id: str, after: int = -1) -> list[dict[str, Any]]:
    """Return resumable knowledge ingestion events for one session."""
    require_session_access(session_id)
    return KnowledgeService().events(
        str(job_id or "").strip(), session_id=str(session_id or "").strip(), after=int(after)
    )


def list_runs(session_id: str | None = None) -> list[dict[str, Any]]:
    if session_id:
        require_session_access(session_id)
    owned = runtime.STATE_STORE.ownership.owned_ids()
    return [job for job in get_queue().list(str(session_id or "").strip() or None) if job["session_id"] in owned]


def handle_request(
    request: str,
    session_id: str | None = None,
    model_key: str = DEFAULT_AGENT_MODEL_KEY,
    max_turns: int = DEFAULT_MAX_TURNS,
    log_fn: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Run Pipeline2Agent from application code."""
    return run_agent(request, session_id, model_key, max_turns, log_fn)


def handle_approval(
    session_id: str,
    approved: bool,
    approval_id: str,
    log_fn: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Approve or reject the pending SDK tool call for a session."""
    require_session_access(session_id)
    result = resume_agent(session_id, approved, approval_id, log_fn=log_fn)
    queue = get_queue()
    pending = queue.pending_for_session(session_id)
    if pending is not None:
        queue_status = result_status(result)
        queue.update(
            pending["run_id"],
            queue_status,
            result=result,
            error=result.get("answer") if queue_status == "failed" else None,
        )
    return result


def update_session_metadata(
    session_id: str,
    *,
    title: str | None = None,
    pinned: bool | None = None,
) -> dict[str, Any]:
    """Rename or pin a conversation in the application session index."""
    return update_session(session_id, title=title, pinned=pinned)


def list_session_messages(session_id: str) -> dict[str, Any]:
    """Read displayable conversation items from the SDK session store."""
    import asyncio

    identifier = str(session_id or "").strip()
    if not identifier:
        return {"session_id": None, "messages": []}
    require_session_access(identifier)
    metadata = runtime.STATE_STORE.get_session(identifier)

    async def _list() -> dict[str, Any]:
        items = []
        if Path(runtime.SESSION_DB).exists():
            session = SQLiteSession(identifier, db_path=runtime.SESSION_DB)
            try:
                items = await session.get_items()
            finally:
                session.close()
        messages = []
        for item in items:
            role = str(item.get("role") or "") if isinstance(item, dict) else ""
            if role not in {"user", "assistant"}:
                continue
            text = _session_item_text(item.get("content"))
            if role == 'user':
                from web_bridge import clean_user_message
                text = clean_user_message(text)
            if text:
                messages.append({"role": role, "text": text})
        stored_results = metadata.metadata.get("message_results", []) if metadata else []
        if not isinstance(stored_results, list):
            stored_results = []
        result_index = 0
        current_request = ""
        workspace_root = (metadata.metadata.get("run") or {}).get("session_dir") if metadata else None

        def same_public_text(left, right):
            # The SDK stores original text; result envelopes redact host and
            # runtime paths. Compare the same public projection so a final
            # pipeline answer keeps its evidence and saved activity on reload.
            return public_payload(str(left or "").strip(), workspace_root) == public_payload(
                str(right or "").strip(), workspace_root)

        for message in messages:
            if message.get("role") == "user":
                current_request = str(message.get("text") or "")
                continue
            if message.get("role") != "assistant":
                continue
            # SDK history includes intermediate assistant messages as well as
            # final answers. Only advance the saved-result cursor on a match;
            # otherwise one progress message discards every later result.
            for candidate_index in range(result_index, len(stored_results)):
                entry = stored_results[candidate_index]
                if not isinstance(entry, dict):
                    continue
                # Current metadata stores the request/answer pair so results
                # still align when a session predates structured-result
                # persistence. Accept the older direct-result shape too.
                if "result" in entry:
                    if (
                        same_public_text(entry.get("request"), current_request)
                        and same_public_text(entry.get("answer"), message.get("text"))
                    ):
                        if isinstance(entry.get("result"), dict) and _has_renderable_result(entry["result"]):
                            message["result"] = entry["result"]
                        result_index = candidate_index + 1
                        break
                    continue
                if _has_renderable_result(entry):
                    message["result"] = entry
                result_index = candidate_index + 1
                break
        last_approval = metadata.metadata.get("last_approval") if metadata else None
        if isinstance(last_approval, dict):
            for message in reversed(messages):
                if message.get("role") == "assistant":
                    message.setdefault("result", {})["approval_decision"] = last_approval
                    break
        pending = metadata.metadata.get("pending_run") if metadata else None
        # The metadata snapshot is the normal source for a pending approval.
        # A detached worker also records the same state in the durable run
        # queue, so use that record when a page reload races the metadata
        # write (or when an older session was created before snapshots were
        # persisted there). This keeps an approval reviewable after reload.
        if not isinstance(pending, dict) or not isinstance(pending.get("approvals"), list):
            try:
                queued = get_queue().pending_for_session(identifier)
            except (OSError, ValueError, sqlite3.Error):
                queued = None
            queued_result = queued.get("result") if isinstance(queued, dict) else None
            if isinstance(queued_result, dict) and isinstance(queued_result.get("approvals"), list):
                pending = {
                    "approvals": queued_result["approvals"],
                    "elapsed_seconds": queued_result.get("elapsed_seconds"),
                    "model_key": queued_result.get("model_key") or queued.get("model_key"),
                    "max_turns": queued_result.get("max_turns") or queued.get("max_turns"),
                    "evidence": queued_result.get("evidence"),
                    "trace": queued_result.get("trace"),
                }
        pending_payload = None
        if pending:
            from tools.infrastructure.tool_support.evidence import EvidenceCollector
            pending_evidence = pending.get("evidence")
            if not isinstance(pending_evidence, dict):
                pending_evidence = EvidenceCollector().collect(pending.get("tool_results") or [])
            pending_payload = {
                "session_id": identifier,
                "answer": "Review the requested tool arguments and approve or reject each pending call.",
                "status": "pending_approval",
                "approval_required": True,
                "approvals": pending["approvals"],
                "elapsed_seconds": float(pending.get("elapsed_seconds") or 0.0),
                "model_key": pending.get("model_key"),
                "max_turns": pending.get("max_turns"),
                "evidence": pending_evidence,
                "trace": pending.get("events") if isinstance(pending.get("events"), list) else (pending.get("trace") or []),
            }
        return {
            "session_id": identifier,
            "messages": messages,
            "pending_approval": pending_payload,
        }

    return asyncio.run(_list())


def _session_item_text(content: Any) -> str:
    """Extract readable text while ignoring tool-call metadata."""
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts = [_session_item_text(item) for item in content]
        return "\n".join(part for part in parts if part).strip()
    if isinstance(content, dict):
        for key in ("text", "output_text", "content"):
            if key in content:
                value = _session_item_text(content[key])
                if value:
                    return value
    return ""


def write_workspace_file(
    session_id: str | None,
    filename: str,
    data: bytes,
    content_type: str = "",
) -> dict[str, Any]:
    """Store one uploaded file in the SDK sandbox workspace."""
    import tempfile
    from harness.sandbox import execution_access
    from isolation.storage import publish
    identifier = str(session_id or '').strip() or str(uuid4())
    with runtime.STATE_STORE.locked_session(identifier):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / 'data'
            source.write_bytes(data)
            return publish(execution_access(), identifier, filename, source, len(data))


def list_workspace_files(session_id: str | None) -> dict[str, Any]:
    """List files in one SDK sandbox workspace."""
    import asyncio
    identifier = str(session_id or "").strip()
    if not identifier:
        return {"session_id": None, "files": []}
    require_session_access(identifier)

    async def _list() -> dict[str, Any]:
        async with open_workspace(identifier) as workspace:
            return {"session_id": identifier, "files": await list_files(workspace)}

    result = asyncio.run(_list())
    from harness.sandbox import execution_access
    from tools.infrastructure.pipeline_engine.broker import remote_files
    access = execution_access()
    result['files'].extend(remote_files(access.workspace(identifier), access=access))
    return result


def delete_workspace_file(session_id: str, path: str) -> bool:
    """Delete one workspace file using its workspace-relative path."""
    import asyncio
    require_session_access(session_id)

    async def _delete() -> bool:
        try:
            async with open_workspace(session_id) as workspace:
                await delete_file(workspace, path)
            return True
        except (FileNotFoundError, ValueError):
            return False

    return asyncio.run(_delete())


def read_workspace_file(session_id: str, path: str) -> bytes:
    """Read one workspace file through the SDK sandbox filesystem."""
    import asyncio
    require_session_access(session_id)

    async def _read() -> bytes:
        async with open_workspace(session_id) as workspace:
            return await read_file(workspace, path)

    return asyncio.run(_read())
