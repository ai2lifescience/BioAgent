"""Search one biological database for annotations and metadata."""

from __future__ import annotations

import hashlib
import json
from typing import Annotated

from agents import RunContextWrapper
from pydantic import Field

from harness.context import AgentRunContext
from tools.infrastructure.providers.database.contracts import LookupPage
from tools.infrastructure.providers.database.registry import PROVIDERS, DatabaseName
from tools.infrastructure.providers.database.service import search_bio_database_tool
from tools.infrastructure.tool_support.artifacts import output, write_json
from tools.infrastructure.tool_support.decorators import bio_function_tool
from tools.infrastructure.tool_support.evidence import EvidenceArtifact, EvidenceRecord
from tools.infrastructure.tool_support.operations import invoke
from tools.infrastructure.tool_support.results import FunctionContract, FunctionResult


_OPERATION_HELP = "Leave null for the source default. " + " ".join(
    f"{name} supports {', '.join(provider.operations)}." for name, provider in PROVIDERS.items()
)


class LookupResult(LookupPage, FunctionContract):
    evidence_path: str | None = None


def _evidence(page: LookupPage) -> EvidenceArtifact:
    sources = []
    for record in page.records:
        url = record.get("url") or page.provenance["endpoint"]
        title = record.get("title") or record.get("name") or record.get("id") or page.query
        text = json.dumps(
            {
                "database": page.database,
                "operation": page.operation,
                "query": page.query,
                "retrieval_status": page.retrieval_status,
                "warnings": page.warnings,
                "provenance": page.provenance,
                "record": record,
            },
            ensure_ascii=False,
            sort_keys=True,
        )
        if len(text) > 8192:
            text = json.dumps({"truncated": True, "excerpt": text[:3800]}, ensure_ascii=False)
        # Repeated lookups of the same record and release share an evidence ID.
        identity = json.dumps([page.operation, page.provenance.get("release"), record], sort_keys=True)
        digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20]
        sources.append(
            EvidenceRecord(
                id=f"{page.database}-{digest}",
                title=str(title)[:500],
                source=page.database,
                url=str(url),
                text=text,
                retrieved_at=str(page.provenance["retrieved_at"]),
            )
        )
    return EvidenceArtifact(schema_version=1, sources=sources)


def _operation(*, context, export_evidence=False, **arguments):
    result = search_bio_database_tool(**arguments)
    if export_evidence and result["records"] and result["retrieval_status"] in {"matched", "partial"}:
        document = _evidence(LookupPage.model_validate(result))
        file = write_json(context, "database_evidence.json", document.model_dump(mode="json"))
        return output({**result, "evidence_path": file["path"]}, file)
    return output(result)


@bio_function_tool()
async def database_lookup(
    ctx: RunContextWrapper[AgentRunContext],
    database: Annotated[DatabaseName, Field(description="Database source for metadata.")],
    query: Annotated[str, Field(description="Source-specific search text, identifier, symbol or set name.")],
    max_results: Annotated[int, Field(ge=1, le=25)] = 5,
    operation: Annotated[str | None, Field(description=_OPERATION_HELP)] = None,
    taxid: Annotated[
        int | None,
        Field(
            ge=1,
            le=2_147_483_647,
            description="UniProt, QuickGO annotation or gene product search, Ensembl (9606), or MSigDB (9606 or 10090).",
        ),
    ] = None,
    release: Annotated[
        str | None, Field(description="Optional Ensembl or MSigDB release. Check retrieval_status.")
    ] = None,
    candidates: Annotated[
        list[str] | None,
        Field(
            min_length=1,
            max_length=25,
            description="Candidate gene symbols for MSigDB membership checks or an Ensembl chromosome band.",
        ),
    ] = None,
    export_evidence: Annotated[
        bool, Field(description="Save matched or partial records as workspace evidence.")
    ] = False,
) -> FunctionResult[LookupResult]:
    """Retrieve public database metadata. Check retrieval_status for coverage and release mismatches.

    Ensembl location accepts comma-separated human symbols or a chromosome band with candidates.
    Use MSigDB membership for human or mouse gene sets, gtrd for a factor and mirdb for a miRNA
    (miRDB v6.0). ClinVar summary accepts a numeric public record ID only.
    """
    arguments = {"database": database, "query": query, "max_results": max_results, "export_evidence": export_evidence}
    for name, value in (("operation", operation), ("taxid", taxid), ("release", release), ("candidates", candidates)):
        if value is not None:
            arguments[name] = value
    return await invoke(ctx.context, "database_lookup", _operation, arguments, FunctionResult[LookupResult])


__all__ = ["database_lookup"]
