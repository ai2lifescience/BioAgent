"""Minimal WDL runner for approved pipeline folders."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from tools.infrastructure.pipeline_engine import process as subprocess
from typing import Any, Iterator
from urllib.parse import urlparse

from tools.infrastructure.pipeline_engine.engine.config import write_runtime_config
from tools.infrastructure.pipeline_engine.engine.inputs import pipeline_input_specs, stringify_input_value
from tools.infrastructure.pipeline_engine.engine.input_storage import OutputDownloader
from tools.infrastructure.pipeline_engine.engine.outputs import finalize_output_records
from tools.infrastructure.pipeline_engine.engine.paths import (
    PROJECT_ROOT,
    read_json,
    resolve_pipeline_file,
    resolve_pipeline_input_path,
)
from tools.infrastructure.pipeline_engine.engine.types import PipelineContext, RuntimeConfigWrite
from tools.infrastructure.pipeline_engine.engine.wdl_options import write_options_runtime_json
from tools.infrastructure.pipeline_engine.engine.wdl_runtime import (
    normalize_wdl_engine,
    resolve_wdl_engine,
)


def run_wdl_pipeline(
    context: PipelineContext,
    dry_run: bool = False,
    selected_engine: str | None = None,
    cromwell_url: str | None = None,
) -> dict[str, Any]:
    """Run a WDL pipeline with the selected local or Cromwell backend."""
    selected_engine = (
        normalize_wdl_engine(selected_engine)
        if selected_engine is not None
        else resolve_wdl_engine()
    )
    if selected_engine == "cromwell" and not dry_run:
        from tools.infrastructure.pipeline_engine.engine.cromwell import run_cromwell_pipeline

        return run_cromwell_pipeline(
            context,
            cromwell_url=cromwell_url,
        )
    if selected_engine not in {"miniwdl", "cromwell"}:
        raise ValueError(
            f"Unsupported WDL engine '{selected_engine}'. Supported engines: miniwdl, cromwell."
        )

    workflow_path = resolve_pipeline_file(
        context.pipeline_dir,
        str(context.runner_config.get("workflow") or "workflow.wdl"),
        fallback="workflow.wdl",
        label="WDL workflow",
    )
    runtime_config = write_runtime_config(context)
    inputs_path = write_wdl_inputs(context, runtime_config)
    options_path = write_wdl_options(context)
    engine_dir = context.run_dir / "wdl_engine"
    engine_dir.mkdir(parents=True, exist_ok=True)
    outputs_json = context.run_dir / "wdl.outputs.json"

    if dry_run:
        command = [miniwdl_executable(), "check", str(workflow_path)]
    else:
        command = [
            miniwdl_executable(),
            "run",
            "--dir",
            str(engine_dir),
            "-o",
            str(outputs_json),
            "--no-color",
            str(workflow_path),
            "-i",
            str(inputs_path),
        ]

    completed = subprocess.run(
        command,
        cwd=str(PROJECT_ROOT),
        text=True,
        capture_output=True,
        timeout=context.timeout,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(miniwdl_error(completed))

    if not dry_run:
        copy_declared_outputs(runtime_config.output_records, load_outputs(outputs_json))

    files, output_records = finalize_output_records(
        runtime_config.output_records,
        require_outputs=not dry_run,
    )
    metrics_path = output_path_by_name(output_records, "metrics")
    report_path = output_path_by_name(output_records, "report")
    return {
        "status": "ok",
        "pipeline": str(context.runner_config.get("name", context.pipeline_name)),
        "pipeline_name": context.pipeline_name,
        "engine": "wdl",
        "wdl_engine": selected_engine,
        "dry_run": dry_run,
        "config_path": str(runtime_config.path),
        "inputs_path": str(inputs_path),
        "options_path": str(options_path) if options_path else "",
        "runner_config_path": str(context.runner_config_path),
        "raw_config_path": str(context.raw_config_path),
        "workflow_path": str(workflow_path),
        "input_path": str(context.input_path),
        "original_input_path": str(context.original_input_path),
        "session_input_path": str(context.session_input_path or ""),
        "input_staged": context.input_staged,
        "input_overrides": {
            key: stringify_input_value(path)
            for key, path in context.resolved_input_overrides.items()
        },
        "run_dir": str(context.run_dir),
        "output_dir": str(context.output_dir),
        "engine_dir": str(engine_dir),
        "label": context.label,
        "returncode": completed.returncode,
        "command": command,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "metrics_path": str(metrics_path) if metrics_path else "",
        "report_path": str(report_path) if report_path else "",
        "output_records": output_records,
        "files": [] if dry_run else files,
        "metrics": {} if dry_run or not metrics_path else read_json(metrics_path),
    }


def write_wdl_inputs(
    context: PipelineContext,
    runtime_config: RuntimeConfigWrite | None = None,
) -> Path:
    """Write WDL input JSON from resolved config and selected runtime files.

    ``write_runtime_config`` applies runner presets and parameter overrides.
    Use that resolved mapping when an engine run is being prepared; callers
    that only need the native input fixture can omit it and retain the original
    config-only behavior.
    """
    source_config = (
        runtime_config.config
        if runtime_config is not None and runtime_config.config
        else context.raw_config
    )
    inputs = {
        key: source_config[key]
        for key in _wdl_input_keys(context)
        if key in source_config
    }
    for key, path in context.resolved_input_overrides.items():
        inputs[key] = stringify_input_value(path)

    for spec in pipeline_input_specs(context.runner_config).values():
        key = str(spec.get("config_key") or "")
        value = inputs.get(key)
        if not key or not value:
            continue
        if isinstance(value, list):
            resolved_values = []
            for item in value:
                resolved = resolve_pipeline_input_path(str(item), context.pipeline_dir)
                resolved_values.append(str(resolved) if resolved.exists() else str(item))
            inputs[key] = resolved_values
        else:
            resolved = resolve_pipeline_input_path(str(value), context.pipeline_dir)
            if resolved.exists():
                inputs[key] = str(resolved)

    path = context.run_dir / "inputs.runtime.json"
    path.write_text(json.dumps(inputs, indent=2) + "\n", encoding="utf-8")
    return path


def _wdl_input_keys(context: PipelineContext) -> set[str]:
    """Return workflow input keys declared by the runner or native input file."""
    keys = set(context.raw_config)
    for spec in pipeline_input_specs(context.runner_config).values():
        key = str(spec.get("config_key") or "").strip()
        if key:
            keys.add(key)
    for name, spec in (context.runner_config.get("param_overrides") or {}).items():
        if isinstance(spec, str):
            keys.add(spec)
        elif isinstance(spec, dict):
            key = str(spec.get("config_key") or spec.get("wdl_key") or spec.get("key") or name).strip()
            if key:
                keys.add(key)
    for values in (context.runner_config.get("presets") or {}).values():
        if isinstance(values, dict):
            keys.update(str(key) for key in values)
    return keys


def write_wdl_options(
    context: PipelineContext,
    output_storage_mount_prefix: str | None = None,
) -> Path | None:
    """Write optional WDL options JSON into the run directory."""
    value = context.runner_config.get("options_json") or context.runner_config.get("options_file")
    if not value and not output_storage_mount_prefix:
        return None
    source = resolve_pipeline_file(
        context.pipeline_dir,
        str(value),
        fallback="options.json",
        label="WDL options file",
    ) if value else None
    target = context.run_dir / "options.runtime.json"
    return write_options_runtime_json(
        source,
        target,
        context.run_dir,
        output_storage_mount_prefix=output_storage_mount_prefix,
    )


def load_outputs(path: Path) -> dict[str, Any]:
    """Load the output map written by `miniwdl run -o`."""
    if not path.exists():
        return {}
    value = read_json(path)
    outputs = value.get("outputs") if isinstance(value.get("outputs"), dict) else value
    return outputs if isinstance(outputs, dict) else {}


def iter_output_files(
    record: dict[str, Any], value: Any,
) -> Iterator[tuple[dict[str, Any], Any]]:
    """Give each WDL file array member its own stable artifact name and destination."""
    if not isinstance(value, list) or not record.get("path"):
        yield record, value
        return

    def flatten(items):
        for item in items:
            if isinstance(item, list):
                yield from flatten(item)
            else:
                yield item

    target = Path(record["path"])
    found = False
    for index, child in enumerate(flatten(value)):
        found = True
        yield {
            **record,
            "name": f"{record.get('name', 'output')}[{index}]",
            "path": str(target.with_name(f"{index}-{target.name}")),
        }, child
    if not found and record.get("required", True):
        raise FileNotFoundError(f"Required output array {record.get('name', 'output')} is empty.")


def copy_declared_outputs(
    output_records: list[dict[str, Any]],
    output_map: dict[str, Any],
    remote_downloader: OutputDownloader | None = None,
) -> None:
    """Copy WDL outputs into the Pipeline2Agent-declared artifact paths."""
    # Finalization checks the same individual paths as remote artifact collection.
    expanded = [
        (item, value)
        for record in output_records
        for item, value in iter_output_files(record, output_value(record, output_map))
    ]
    output_records[:] = [item for item, _ in expanded]
    for record, source_value in expanded:
        if not record.get("path"):
            continue
        target = Path(record["path"])
        if target.exists():
            continue
        if remote_downloader is not None:
            remote_source = output_value_as_string(source_value)
            if remote_source and remote_downloader.download(remote_source, target):
                continue
        source = path_from_output_value(source_value)
        if source is None or not source.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            shutil.copy2(source, target)


def output_source(record: dict[str, Any], output_map: dict[str, Any]) -> Path | None:
    return path_from_output_value(output_value(record, output_map))


def output_value(record: dict[str, Any], output_map: dict[str, Any]) -> Any:
    """Return the raw Cromwell value for a declared WDL output."""
    wdl_output = str(record.get("wdl_output") or "")
    if wdl_output in output_map:
        return output_map[wdl_output]
    short_name = wdl_output.split(".")[-1] if wdl_output else str(record.get("name") or "")
    for key, value in output_map.items():
        if key != wdl_output and key.split(".")[-1] != short_name:
            continue
        return value
    return None


def output_value_as_string(value: Any) -> str | None:
    """Extract a path or URI from a Cromwell output value."""
    if isinstance(value, dict):
        value = value.get("path") or value.get("location") or value.get("value")
    if isinstance(value, list):
        return output_value_as_string(value[0]) if value else None
    return value.strip() if isinstance(value, str) and value.strip() else None


def path_from_output_value(value: Any) -> Path | None:
    if isinstance(value, dict):
        value = value.get("path") or value.get("location") or value.get("value")
    if isinstance(value, list):
        return path_from_output_value(value[0]) if value else None
    if not isinstance(value, str) or not value:
        return None

    parsed = urlparse(value)
    if parsed.scheme == "file":
        return Path(parsed.path).resolve()
    if parsed.scheme:
        return None
    return Path(value).resolve()


def output_path_by_name(output_records: list[dict[str, Any]], name: str) -> Path | None:
    for record in output_records:
        if record.get("name") == name and record.get("path"):
            return Path(str(record["path"]))
    return None


def miniwdl_executable() -> str:
    executable = shutil.which("miniwdl")
    if executable:
        return executable
    raise RuntimeError("miniwdl is not installed. Install it with `pip install miniwdl`.")


def miniwdl_error(completed: subprocess.CompletedProcess[str]) -> str:
    output = str(completed.stderr or completed.stdout or "")
    if docker_unavailable(output):
        return (
            "WDL pipeline failed: miniwdl could not connect to Docker. "
            "Start Docker, or configure your miniwdl environment to use another runtime backend."
        )
    if docker_image_unavailable(output):
        return (
            "WDL pipeline failed: Docker could not resolve or pull the WDL task image. "
            "Pull the image manually, fix Docker registry/network access, or set a local image "
            "in the task runtime block of workflow.wdl."
        )
    details = compact_output(output)
    return f"WDL pipeline failed with exit code {completed.returncode}: {details}"


def docker_unavailable(text: str) -> bool:
    return (
        "DockerException" in text
        or "Error while fetching server API version" in text
        or "docker.errors.DockerException" in text
    )


def docker_image_unavailable(text: str) -> bool:
    return (
        "images/create" in text
        or "failed to resolve reference" in text
        or "No such image" in text
        or "docker.errors.ImageNotFound" in text
        or "docker.errors.APIError" in text and "image" in text.lower()
    )


def compact_output(text: str) -> str:
    lines = [line for line in str(text or "").splitlines() if line.strip()]
    return "\n".join(lines[-20:]) if lines else "<no miniwdl output>"
