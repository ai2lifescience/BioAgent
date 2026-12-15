"""Versioned evidence artifacts and compact evidence summaries for a run."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from .results import FunctionContract


class EvidenceRecord(FunctionContract):
    """One bounded source record persisted by search and retrieval tools."""

    id: str
    title: str
    url: str
    source: str
    text: str
    pmid: str | None = None
    year: str | None = None
    retrieved_at: str


class EvidenceArtifact(FunctionContract):
    """Workspace artifact format passed between evidence tools and report agents."""

    schema_version: Literal[1]
    sources: list[EvidenceRecord]


RESULT_COUNT_KEYS = (
    "source_count",
    "matched_count",
    "downloaded_count",
    "record_count",
    "chunk_count",
    "citation_count",
    "hit_count",
    "atom_count",
    "chain_count",
    "residue_count",
    "ligand_count",
    "model_count",
    "genome_length",
    "feature_count",
    "gene_count",
    "cds_count",
    "orf_count",
    "bytes",
    "returncode",
)
RESULT_ID_KEYS = ("rid", "pdb_id", "file_format")
RESULT_PATH_KEYS = (
    "source_path",
    "sequence_path",
    "features_path",
    "table_path",
    "evidence_path",
    "index_path",
    "fasta_path",
    "fasta_paths",
    "structure_path",
    "structure_paths",
    "metadata_path",
    "metadata_paths",
    "report_path",
    "image_path",
    "image_paths",
    "genome_map_path",
    "reference_path",
    "session_input_path",
    "upload_path",
    "runner_config_path",
    "raw_config_path",
    "config_path",
    "metrics_path",
    "bakta_json_path",
    "inference_path",
    "hypotheticals_path",
    "plot_svg_path",
    "plot_png_path",
    "plot_path",
    "output_dir",
)
WEB_RESULT_KEYS = ("retrieval_status", "matched_terms", "missing_terms", "returned", "truncated")
RETRIEVAL_KEYS = {
    "database_lookup": ("database", "retrieval_status", "provenance", "warnings"),
    "web_fetch": WEB_RESULT_KEYS,
    "web_search": WEB_RESULT_KEYS,
    "pubmed_search": ("returned", "truncated"),
}
COMPACT_RESULT_KEYS = (
    "job_id",
    "workflow_id",
    "plan_id",
    "logs",
    "bundle_path",
    "metrics",
    "tables",
    "needs_parameters",
    "required_parameters",
    "parameter_errors",
    "tool",
    "status",
    "state",
    "error",
    "summary",
    "needs_input",
    "pipeline_name",
    "presentation",
    "requested_inputs",
    "output_records",
    "config_overrides",
    "staged_config_paths",
    "workspace_paths",
    "sources",
    "matches",
    "groups",
    "missing_values",
    "dtypes",
    "sample",
    "changed_files",
    "test_result",
    "command",
    "operation",
    *RESULT_COUNT_KEYS,
    *RESULT_ID_KEYS,
    *RESULT_PATH_KEYS,
)

QUERY_KEYS = (
    "term",
    "terms",
    "genes",
    "accessions",
    "query",
    "question",
    "species",
    "species_name",
    "organism",
)
DATABASE_KEYS = ("db", "database")
EVIDENCE_LIST_KEYS = ("sources", "citations", "records", "results", "retrieved_chunks", "hits")


def _append_unique(values: list[Any], value: Any) -> None:
    if value not in values:
        values.append(value)


def collect_output_paths(value: Any) -> list[str]:
    """Collect path-like output values for evidence summaries."""

    paths: list[str] = []

    def visit(item: Any, key: str = "") -> None:
        if isinstance(item, dict):
            for subkey, subitem in item.items():
                visit(subitem, str(subkey))
            return
        if isinstance(item, list):
            for subitem in item:
                visit(subitem, key)
            return
        if isinstance(item, str) and item and (
            key.endswith("_path") or key.endswith("_paths") or key in {"output_dir", "changed_files"}
        ):
            _append_unique(paths, item)

    visit(value)
    return paths


def _collect_urls(value: Any, urls: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "url" and isinstance(item, str) and item:
                _append_unique(urls, item)
            else:
                _collect_urls(item, urls)
    elif isinstance(value, list):
        for item in value:
            _collect_urls(item, urls)


def _collect_metadata(value: dict[str, Any], evidence: dict[str, Any]) -> None:
    """Extract the fields shared by tool arguments and results."""
    for path in collect_output_paths(value):
        _append_unique(evidence["files"], path)
    for key in QUERY_KEYS:
        item = value.get(key)
        if isinstance(item, list):
            for subitem in item:
                if subitem:
                    _append_unique(evidence["query_terms"], str(subitem))
        elif item:
            _append_unique(evidence["query_terms"], str(item))
    for key in DATABASE_KEYS:
        item = value.get(key)
        if item:
            _append_unique(evidence["databases"], str(item))


def _candidate_item(item: dict[str, Any]) -> dict[str, Any]:
    metadata = item.get("metadata")
    if isinstance(metadata, dict):
        return {**metadata, **item}
    return item


def _collect_record_id(candidate: dict[str, Any], evidence: dict[str, Any]) -> None:
    if candidate.get("pmid"):
        _append_unique(evidence["record_ids"], f"PMID:{candidate['pmid']}")
        return
    if candidate.get("accession"):
        _append_unique(evidence["record_ids"], str(candidate["accession"]))
        return
    if candidate.get("identifier"):
        _append_unique(evidence["record_ids"], str(candidate["identifier"]))
        return
    if candidate.get("rid"):
        _append_unique(evidence["record_ids"], f"BLAST:{candidate['rid']}")
        return
    record_id = candidate.get("id") or candidate.get("doc_id")
    if record_id and not str(record_id).startswith("S"):
        _append_unique(evidence["record_ids"], str(record_id))


def _collect_citation(candidate: dict[str, Any], evidence: dict[str, Any]) -> None:
    if not any(candidate.get(key) for key in ("title", "name", "source", "url", "pmid", "year")):
        return
    citation = {
        "id": candidate.get("id"),
        "title": candidate.get("title") or candidate.get("name"),
        "source": candidate.get("source") or candidate.get("database"),
        "pmid": candidate.get("pmid"),
        "url": candidate.get("url"),
        "year": candidate.get("year"),
    }
    _append_unique(evidence["citations"], citation)


def _collect_evidence_items(result: dict[str, Any], evidence: dict[str, Any]) -> None:
    for key in EVIDENCE_LIST_KEYS:
        items = result.get(key)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            candidate = _candidate_item(item)
            _collect_record_id(candidate, evidence)
            _collect_citation(candidate, evidence)
            query_translation = item.get("query_translation")
            if query_translation:
                _append_unique(evidence["query_terms"], str(query_translation))


def _run_output(record: dict[str, Any], fields: dict[str, Any]) -> dict[str, Any]:
    """Retain the outer status and show arguments when there is no compact result."""
    output = {"tool": str(record.get("tool") or ""), **fields}
    if fields.keys() <= {"tool"} and record.get("arguments"):
        output["arguments"] = record["arguments"]
    for key in ("status", "error"):
        if record.get(key):
            output[key] = record[key]
    return output


def _call_output(record: dict[str, Any], fields: dict[str, Any]) -> dict[str, Any]:
    """Keep nested call metadata, giving explicit result fields precedence."""
    output = {key: record.get(key) for key in ("tool", "status", "category", "risk_level")}
    if record.get("error"):
        output["error"] = record["error"]
    output.update(fields)
    return {key: value for key, value in output.items() if value not in (None, "", [])}


def _collect_record(record: dict[str, Any], evidence: dict[str, Any], *, nested: bool) -> None:
    tool = record.get("tool") if nested else str(record.get("tool") or "")
    if tool:
        _append_unique(evidence["tools"], str(tool))

    arguments = record.get("arguments")
    if isinstance(arguments, dict):
        _collect_metadata(arguments, evidence)

    result = record.get("result") or {}
    if not isinstance(result, dict):
        # Only top-level outputs preserve raw values. A nested call can still report an error.
        if not nested:
            evidence["outputs"].append({"tool": tool, "result": result})
            return
        result = {}

    _collect_metadata(result, evidence)
    _collect_urls(result, evidence["urls"])
    _collect_evidence_items(result, evidence)
    if record.get("status") in {"error", "blocked"}:
        _append_unique(evidence["tool_errors"], {
            "tool": tool,
            "error": record.get("error"),
            "error_type": record.get("error_type"),
        })

    keys = COMPACT_RESULT_KEYS + RETRIEVAL_KEYS.get(tool, ())
    fields = {key: result[key] for key in keys if key in result}
    if nested:
        evidence["tool_outputs"].append(_call_output(record, fields))
    else:
        evidence["outputs"].append(_run_output(record, fields))


@dataclass
class EvidenceCollector:
    """Collect record IDs, URLs, query terms, citations, and files from results."""

    retrieval_date: str = field(default_factory=lambda: date.today().isoformat())

    def collect(self, tool_results: list[dict[str, Any]]) -> dict[str, Any]:
        evidence: dict[str, Any] = {
            "retrieval_date": self.retrieval_date,
            "tools": [],
            "databases": [],
            "query_terms": [],
            "record_ids": [],
            "citations": [],
            "urls": [],
            "files": [],
            "outputs": [],
            "tool_outputs": [],
            "tool_errors": [],
        }

        for record in tool_results:
            _collect_record(record, evidence, nested=False)
            calls = record.get("tool_calls")
            if isinstance(calls, list):
                for call in calls:
                    if isinstance(call, dict):
                        _collect_record(call, evidence, nested=True)

        return evidence


__all__ = ["EvidenceArtifact", "EvidenceCollector", "EvidenceRecord", "collect_output_paths"]
