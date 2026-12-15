"""UniProt REST API adapter."""

from __future__ import annotations

from typing import Any

from tools.infrastructure.providers.database.contracts import (
    UnsupportedQuery,
    page_status,
    required_id,
    response_object,
    response_rows,
)
from tools.infrastructure.tool_support.http import request_http, response_provenance


UNIPROT_SEARCH_URL = "https://rest.uniprot.org/uniprotkb/search"
UNIPROT_ALLOWED_HOSTS = frozenset({"rest.uniprot.org"})
_REVIEW_STATUS = {"UniProtKB reviewed (Swiss-Prot)": True, "UniProtKB unreviewed (TrEMBL)": False}


def _first_text(value: Any) -> str:
    if isinstance(value, list):
        for item in value:
            text = _first_text(item)
            if text:
                return text
    if isinstance(value, dict):
        for key in ("fullName", "shortName", "value"):
            text = _first_text(value.get(key))
            if text:
                return text
    if isinstance(value, str):
        return value
    return ""


def search_uniprot(
    query: str,
    max_results: int = 5,
    taxid: int | None = None,
    *,
    operation: str | None = None,
) -> dict[str, Any]:
    if operation not in {None, "search"}:
        raise UnsupportedQuery("UniProt supports the search operation.")
    if taxid is not None and not 1 <= taxid <= 2_147_483_647:
        raise UnsupportedQuery("UniProt requires a positive taxid.")
    limit = max(1, min(max_results, 25))
    params = {
        "query": query if taxid is None else f"({query}) AND (organism_id:{taxid})",
        "format": "json",
        "size": limit,
        "fields": "accession,id,protein_name,organism_name,organism_id,gene_names,reviewed",
    }
    response = request_http("GET", UNIPROT_SEARCH_URL, allowed_hosts=UNIPROT_ALLOWED_HOSTS, params=params)
    payload = response_object(response.json(), "UniProt")
    raw_results = response_rows(payload.get("results"), "UniProt")
    records = []
    for item in raw_results[:limit]:
        accession = required_id(item.get("primaryAccession"), "UniProt")
        protein = item.get("proteinDescription", {}).get("recommendedName", {})
        organism = item.get("organism", {})
        if not isinstance(organism, dict) or (taxid is not None and str(organism.get("taxonId")) != str(taxid)):
            raise ValueError("UniProt did not confirm the requested taxon.")
        records.append(
            {
                "accession": accession,
                "id": item.get("uniProtkbId", ""),
                "name": _first_text(protein) or item.get("uniProtkbId", ""),
                "organism": organism.get("scientificName", ""),
                "taxid": organism.get("taxonId"),
                "genes": [
                    gene.get("geneName", {}).get("value", "")
                    for gene in item.get("genes", [])
                    if gene.get("geneName", {}).get("value")
                ],
                "reviewed": _REVIEW_STATUS.get(item.get("entryType")),
                "url": f"https://www.uniprot.org/uniprotkb/{accession}/entry",
            }
        )

    provenance = response_provenance(UNIPROT_SEARCH_URL, "search")
    if response.headers.get("X-UniProt-Release"):
        provenance["release"] = response.headers["X-UniProt-Release"]
    total = response.headers.get("X-Total-Results", "")
    truncated = len(raw_results) > limit or (total.isdigit() and int(total) > len(records))
    return {
        "database": "uniprot",
        "query": query,
        "operation": "search",
        "record_count": len(records),
        "records": records,
        "provenance": provenance,
        "retrieval_status": page_status(records, truncated=truncated),
    }
