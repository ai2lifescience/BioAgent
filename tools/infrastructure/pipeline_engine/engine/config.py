"""Pipeline runner config loading and runtime config writing."""

from __future__ import annotations

import copy
from pathlib import Path
import re
from typing import Any

from tools.infrastructure.pipeline_engine.config_io import load_yaml_config, write_yaml_config
from tools.infrastructure.pipeline_engine.engine.inputs import (
    rewrite_top_level_path_fields,
    stringify_input_value,
    staged_input_records,
)
from tools.infrastructure.pipeline_engine.engine.outputs import rewrite_output_config_fields
from tools.infrastructure.pipeline_engine.engine.paths import resolve_pipeline_file
from tools.infrastructure.pipeline_engine.engine.types import PipelineContext, RuntimeConfigWrite


def load_pipeline_config(
    pipeline_dir: Path,
    runner_config: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], Path]:
    """Build engine defaults from the manifest and an optional native config.

    Precedence is native file < manifest defaults < manifest params. Explicit
    runtime inputs and parameter overrides are applied when the job is prepared.
    Without a separate file, runner.yaml is the configuration provenance path.
    """
    if runner_config is None:
        runner_config, _ = load_runner_config(pipeline_dir)
    config_file = (
        runner_config.get("config")
        or runner_config.get("config_file")
        or runner_config.get("config_path")
        or runner_config.get("inputs_json")
        or runner_config.get("inputs_file")
    )
    config: dict[str, Any] = {}
    config_path = pipeline_dir / "runner.yaml"
    # Existing external pipelines may still use the conventional base config.
    # An explicitly declared file must exist; never silently ignore a typo.
    if config_file or (pipeline_dir / "config.yaml").is_file():
        config_path = resolve_pipeline_file(
            pipeline_dir,
            str(config_file) if config_file else None,
            fallback="config.yaml",
            label="Pipeline config",
        )
        config = load_yaml_config(config_path)

    defaults = runner_config.get("defaults", {})
    if not isinstance(defaults, dict):
        raise ValueError("runner.yaml defaults must be a mapping.")
    config = _merge_defaults(config, defaults)
    if "params" in runner_config:
        params = runner_config["params"]
        if not isinstance(params, dict):
            raise ValueError("runner.yaml params must be a mapping.")
        existing = config.get("params", {})
        if not isinstance(existing, dict):
            raise ValueError("Pipeline config params must be a mapping.")
        config["params"] = _merge_defaults(existing, params)
    return config, config_path


def _merge_defaults(base: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    """Merge mappings without modifying the manifest or native file values."""
    merged = copy.deepcopy(base)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_defaults(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def load_runner_config(pipeline_dir: Path) -> tuple[dict[str, Any], Path]:
    config_path = pipeline_dir / "runner.yaml"
    return load_yaml_config(config_path), config_path


def write_runtime_config(
    context: PipelineContext,
    extra: dict[str, Any] | None = None,
) -> RuntimeConfigWrite:
    """Write the config file passed to the concrete pipeline engine."""
    runtime_config = copy.deepcopy(context.raw_config)
    input_records = apply_input_overrides(runtime_config, context)
    requested_overrides = apply_runner_preset(
        runtime_config,
        context.config_overrides,
        context.runner_config,
    )
    applied_config_overrides = apply_runner_param_overrides(
        runtime_config,
        requested_overrides,
        context.runner_config,
    )
    if applied_config_overrides is None:
        applied_config_overrides = apply_config_overrides(runtime_config, requested_overrides)
    output_records = rewrite_output_config_fields(runtime_config, context)
    output_config_keys = {str(record.get("config_key") or "") for record in output_records}
    path_records = rewrite_top_level_path_fields(runtime_config, context, skip_keys=output_config_keys)
    runtime_config.update(
        {
            "pipeline_name": context.pipeline_name,
            "input_path": stringify_input_value(context.resolved_input_overrides.get("input_path", context.input_path)),
            "original_input_path": str(context.original_input_path),
            "session_input_path": str(context.session_input_path or ""),
            "input_staged": context.input_staged,
            "run_dir": str(context.run_dir),
            "output_dir": str(context.output_dir),
            "label": context.label,
            "timeout": context.timeout,
            "input_overrides": {
                key: stringify_input_value(path)
                for key, path in context.resolved_input_overrides.items()
            },
            **dict(extra or {}),
        }
    )

    runtime_config_path = context.run_dir / "config.runtime.yaml"
    write_yaml_config(runtime_config, runtime_config_path)
    return RuntimeConfigWrite(
        path=runtime_config_path,
        config=runtime_config,
        staged_config_paths=[*staged_input_records(context), *input_records, *path_records],
        applied_config_overrides=applied_config_overrides,
        output_records=output_records,
    )


def apply_input_overrides(
    runtime_config: dict[str, Any],
    context: PipelineContext,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for config_key, path in context.resolved_input_overrides.items():
        runtime_config[config_key] = stringify_input_value(path)
    for record in context.input_override_records:
        config_key = str(record.get("config_key") or "")
        if not config_key or config_key == "input_path":
            continue
        records.append(dict(record))
    return records


def apply_config_overrides(
    runtime_config: dict[str, Any],
    requested_overrides: dict[str, Any],
) -> dict[str, Any]:
    """Apply request overrides to keys under the base config params."""
    if not requested_overrides:
        return {}

    params = runtime_config.get("params")
    if not isinstance(params, dict):
        raise ValueError("This pipeline does not define base config params.")

    unknown = sorted(set(requested_overrides) - set(params))
    if unknown:
        allowed = ", ".join(sorted(str(key) for key in params)) or "<none>"
        raise ValueError(
            f"Unsupported config override(s): {', '.join(unknown)}. "
            f"Allowed params for this pipeline: {allowed}."
        )

    applied: dict[str, Any] = {}
    for key, requested_value in requested_overrides.items():
        params[key] = coerce_param_value(params[key], requested_value)
        applied[key] = requested_value
    return applied


def validate_assembly_accession(key: str, value: Any) -> None:
    if not isinstance(value, str) or not re.fullmatch(r"GC[AF]_[0-9]{9,12}\.[0-9]+", value):
        raise ValueError(f"{key} must be a versioned GCA or GCF assembly accession.")


def apply_runner_param_overrides(
    runtime_config: dict[str, Any],
    requested_overrides: dict[str, Any],
    runner_config: dict[str, Any],
) -> dict[str, Any] | None:
    """Apply runner-declared parameter overrides directly to config keys."""
    specs = runner_config.get("param_overrides")
    if not isinstance(specs, dict) or not specs:
        return None

    unknown = sorted(set(requested_overrides) - set(str(key) for key in specs))
    if unknown:
        allowed = ", ".join(sorted(str(key) for key in specs)) or "<none>"
        raise ValueError(
            f"Unsupported config override(s): {', '.join(unknown)}. "
            f"Allowed params for this pipeline: {allowed}."
        )

    applied: dict[str, Any] = {}
    for key, requested_value in requested_overrides.items():
        spec = specs.get(key) or {}
        if isinstance(spec, str):
            target_key = spec
            default = _get_runtime_config_value(runtime_config, target_key)
        elif isinstance(spec, dict):
            target_key = str(spec.get("config_key") or spec.get("wdl_key") or spec.get("key") or key)
            default = _get_runtime_config_value(runtime_config, target_key, spec.get("default"))
        else:
            target_key = str(key)
            default = _get_runtime_config_value(runtime_config, target_key)
        value = coerce_param_value(default, requested_value)
        if isinstance(spec, dict) and spec.get("assembly_dir"):
            # Only the installed manifest may supply the Cromwell reference directory.
            validate_assembly_accession(key, value)
            if runtime_config.get(target_key):
                raise ValueError("Choose either an uploaded FASTA or an assembly accession.")
            value = spec["assembly_dir"].rstrip("/") + "/" + value + ".fasta"
        _set_runtime_config_value(runtime_config, target_key, value)
        applied[str(key)] = requested_value
    return applied


def apply_runner_preset(
    runtime_config: dict[str, Any],
    requested_overrides: dict[str, Any],
    runner_config: dict[str, Any],
) -> dict[str, Any]:
    """Apply a runner preset selected by a required user-facing parameter."""
    requested = dict(requested_overrides)
    preset_param = str(runner_config.get("preset_param") or "").strip()
    presets = runner_config.get("presets")
    if not preset_param or not isinstance(presets, dict) or not presets:
        return requested

    param_specs = runner_config.get("param_overrides") or {}
    param_spec = param_specs.get(preset_param) if isinstance(param_specs, dict) else {}
    required = isinstance(param_spec, dict) and bool(param_spec.get("required"))
    selected = requested.get(preset_param)
    if selected in (None, ""):
        if required:
            choices = ", ".join(str(key) for key in presets)
            raise ValueError(
                f"Required pipeline parameter '{preset_param}' is missing. "
                f"Choose one of: {choices}."
            )
        return requested

    normalized = _normalize_preset_name(selected)
    matched_name = next(
        (str(name) for name in presets if _normalize_preset_name(name) == normalized),
        None,
    )
    if matched_name is None:
        choices = ", ".join(str(key) for key in presets)
        raise ValueError(
            f"Unsupported {preset_param} '{selected}'. Choose one of: {choices}."
        )
    preset_values = presets.get(matched_name)
    if not isinstance(preset_values, dict):
        raise ValueError(f"Pipeline preset '{matched_name}' must be a mapping.")
    for key, value in preset_values.items():
        _set_runtime_config_value(runtime_config, str(key), copy.deepcopy(value))
    requested[preset_param] = matched_name
    return requested


def _get_runtime_config_value(
    runtime_config: dict[str, Any],
    key: str,
    default: Any = None,
) -> Any:
    """Read a flat key or a dotted path from the runtime configuration.

    WDL inputs use dotted keys such as ``TemplateWdl.min_length`` while the
    native configs for shell/Nextflow/Snakemake templates commonly nest values
    under ``params``. Supporting both forms keeps runner manifests portable.
    """
    if key in runtime_config:
        return runtime_config[key]
    current: Any = runtime_config
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


def _set_runtime_config_value(runtime_config: dict[str, Any], key: str, value: Any) -> None:
    """Write a flat key or a dotted path without changing existing flat keys."""
    if key in runtime_config:
        runtime_config[key] = value
        return

    parts = key.split(".")
    if len(parts) == 1:
        runtime_config[key] = value
        return

    # Existing flat engine keys can contain dots (for example
    # ``TemplateWdl.min_length``). If the first component is not a mapping,
    # retain that exact key instead of creating a nested structure.
    if not isinstance(runtime_config.get(parts[0]), dict):
        runtime_config[key] = value
        return

    current = runtime_config[parts[0]]
    for part in parts[1:-1]:
        child = current.get(part)
        if not isinstance(child, dict):
            child = {}
            current[part] = child
        current = child
    current[parts[-1]] = value


def _normalize_preset_name(value: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value or "").lower())


def normalize_config_overrides(config_overrides: dict[str, Any] | None) -> dict[str, Any]:
    if config_overrides is None:
        return {}
    if not isinstance(config_overrides, dict):
        raise ValueError("config_overrides must be a mapping.")
    return dict(config_overrides)


def coerce_param_value(existing: Any, requested: Any) -> Any:
    if isinstance(existing, bool) and isinstance(requested, str):
        return requested.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(existing, int) and not isinstance(existing, bool) and isinstance(requested, str):
        return int(requested)
    if isinstance(existing, float) and isinstance(requested, str):
        return float(requested)
    if isinstance(existing, list):
        if isinstance(requested, list):
            return requested
        if isinstance(requested, str) and "," in requested:
            return [item.strip() for item in requested.split(",") if item.strip()]
        return [requested]
    return requested
