"""InterPro REST API adapter."""

from __future__ import annotations

import re
from typing import Any

from tools.infrastructure.providers.database.contracts import (
    UnsupportedQuery,
    page_status,
    required_id,
    response_object,
    response_rows,
)
from tools.infrastructure.tool_support.http import request_http, response_provenance


INTERPRO_BASE_URL = "https://www.ebi.ac.uk/interpro/api"
INTERPRO_ALLOWED_HOSTS = frozenset({"www.ebi.ac.uk"})
INTERPRO_ACCESSION = re.compile(r"^IPR\d{6}$", re.IGNORECASE)
PROTEIN_ACCESSION = re.compile(
    r"^(?:[OPQ][0-9][A-Z0-9]{3}[0-9]|[A-NR-Z][0-9](?:[A-Z][A-Z0-9]{2}[0-9]){1,2})$",
    re.IGNORECASE,
)
OPERATION_ALIASES = {
    "entry": "entry_details",
    "protein": "protein_domains",
    "domains": "protein_domains",
    "search": "entry_search",
}


def query_interpro(
    query: str,
    max_results: int = 5,
    operation: str | None = None,
) -> dict[str, Any]:
    clean_query = query.strip()
    if not clean_query:
        raise UnsupportedQuery("InterPro query must not be empty.")
    limit = max(1, min(int(max_results), 100))
    clean_operation = (operation or "").strip().lower().replace("-", "_")
    clean_operation = OPERATION_ALIASES.get(clean_operation, clean_operation)
    if not clean_operation:
        if INTERPRO_ACCESSION.fullmatch(clean_query):
            clean_operation = "entry_details"
        elif PROTEIN_ACCESSION.fullmatch(clean_query):
            clean_operation = "protein_domains"
        else:
            clean_operation = "entry_search"
    if clean_operation == "entry_details":
        if not INTERPRO_ACCESSION.fullmatch(clean_query):
            raise UnsupportedQuery("InterPro entry identifiers must look like IPR000001.")
        accession = clean_query.upper()
        url = f"{INTERPRO_BASE_URL}/entry/interpro/{accession.lower()}/"
        params = None
    elif clean_operation == "protein_domains":
        if not PROTEIN_ACCESSION.fullmatch(clean_query):
            raise UnsupportedQuery("InterPro protein lookup requires a UniProt-style accession.")
        accession = clean_query.upper()
        url = f"{INTERPRO_BASE_URL}/entry/interpro/protein/uniprot/{accession.lower()}/"
        params = {"page_size": limit}
    elif clean_operation == "entry_search":
        url = f"{INTERPRO_BASE_URL}/entry/interpro/"
        params = {"search": clean_query, "page_size": limit}
    else:
        raise UnsupportedQuery("InterPro supports entry_details, protein_domains or entry_search.")

    response = request_http(
        "GET",
        url,
        allowed_hosts=INTERPRO_ALLOWED_HOSTS,
        params=params,
    )
    payload = {"results": []} if response.status_code == 204 else response_object(response.json(), "InterPro")
    raw_results = response_rows(payload.get("results", [payload] if payload.get("metadata") else None), "InterPro")
    records = [_normalize_interpro_record(item) for item in raw_results[:limit]]
    if clean_operation == "entry_details" and any(row["accession"].upper() != clean_query.upper() for row in records):
        raise ValueError("InterPro returned a different entry.")
    truncated = bool(payload.get("next")) or payload.get("count", len(raw_results)) > len(records)
    return {
        "database": "interpro",
        "query": clean_query,
        "operation": clean_operation,
        "record_count": len(records),
        "records": records,
        "provenance": response_provenance(url, clean_operation),
        "retrieval_status": page_status(records, truncated=truncated),
        "warnings": [],
    }


def _normalize_interpro_record(item: dict[str, Any]) -> dict[str, Any]:
    metadata = item.get("metadata") if isinstance(item.get("metadata"), dict) else item
    accession = required_id(metadata.get("accession") or metadata.get("integrated"), "InterPro")
    if not INTERPRO_ACCESSION.fullmatch(accession):
        raise ValueError("InterPro returned an invalid entry accession.")
    source = metadata.get("source_database")
    if isinstance(source, dict):
        source = source.get("name") or source.get("code")
    record = {
        "accession": accession,
        "name": metadata.get("name") or metadata.get("short_name"),
        "type": metadata.get("type"),
        "source_database": source or "interpro",
        "description": metadata.get("description"),
        "go_terms": _extract_go_terms(metadata),
    }
    proteins = item.get("proteins")
    if isinstance(proteins, list):
        record["protein_count"] = len(proteins)
    locations = item.get("entry_protein_locations")
    if isinstance(locations, list):
        record["locations"] = locations
    return {key: value for key, value in record.items() if value not in (None, "", [])}


def _extract_go_terms(metadata: dict[str, Any]) -> list[str]:
    terms: list[str] = []
    raw_terms = metadata.get("go_terms") or metadata.get("goTerms") or []
    if isinstance(raw_terms, list):
        for term in raw_terms:
            if isinstance(term, str):
                terms.append(term)
            elif isinstance(term, dict):
                identifier = term.get("identifier") or term.get("id")
                if identifier:
                    terms.append(str(identifier))
    return terms
