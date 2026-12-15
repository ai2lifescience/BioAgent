"""QuickGO REST API adapter."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from tools.infrastructure.providers.database.contracts import (
    UnsupportedQuery,
    page_status,
    required_id,
    response_object,
    response_rows,
)
from tools.infrastructure.tool_support.http import request_http, response_provenance


QUICKGO_BASE_URL = "https://www.ebi.ac.uk/QuickGO/services"
QUICKGO_ALLOWED_HOSTS = frozenset({"www.ebi.ac.uk"})
GO_ID = re.compile(r"^GO:\d{7}$", re.IGNORECASE)
ALLOWED_OPERATIONS = {"term_search", "term_details", "annotation_search", "gene_product_search"}


def query_quickgo(
    query: str,
    max_results: int = 25,
    operation: str | None = None,
    taxid: int | None = None,
) -> dict[str, Any]:
    clean_query = query.strip()
    if not clean_query:
        raise UnsupportedQuery("QuickGO query must not be empty.")
    limit = max(1, min(int(max_results), 100))
    if taxid is not None and not 1 <= int(taxid) <= 2_147_483_647:
        raise UnsupportedQuery("QuickGO taxid must be a positive integer.")
    clean_operation = (operation or "").strip().lower().replace("-", "_")
    if not clean_operation:
        clean_operation = "term_details" if GO_ID.fullmatch(clean_query) else "term_search"
    if clean_operation not in ALLOWED_OPERATIONS:
        allowed = ", ".join(sorted(ALLOWED_OPERATIONS))
        raise UnsupportedQuery(f"QuickGO operation must be one of {allowed}.")
    if taxid is not None and clean_operation not in {"annotation_search", "gene_product_search"}:
        raise UnsupportedQuery("QuickGO taxid requires annotation_search or gene_product_search.")

    params: dict[str, Any] | None
    if clean_operation == "term_details":
        if not GO_ID.fullmatch(clean_query):
            raise UnsupportedQuery("QuickGO term details require an identifier such as GO:0008150.")
        url = f"{QUICKGO_BASE_URL}/ontology/go/terms/{quote(clean_query.upper(), safe=':')}"
        params = None
    elif clean_operation == "annotation_search":
        url = f"{QUICKGO_BASE_URL}/annotation/search"
        params = {"geneProductId": clean_query, "limit": limit}
        if taxid is not None:
            params["taxonId"] = int(taxid)
    elif clean_operation == "gene_product_search":
        url = f"{QUICKGO_BASE_URL}/geneproduct/search"
        params = {"query": clean_query, "limit": limit}
        if taxid is not None:
            params["taxonId"] = int(taxid)
    else:
        url = f"{QUICKGO_BASE_URL}/ontology/go/search"
        params = {"query": clean_query, "limit": limit}

    response = request_http(
        "GET",
        url,
        allowed_hosts=QUICKGO_ALLOWED_HOSTS,
        params=params,
    )
    payload = response_object(response.json(), "QuickGO")
    raw_results = response_rows(payload.get("results"), "QuickGO")
    records = [_normalize_quickgo_record(item, clean_operation, taxid) for item in raw_results[:limit]]
    if clean_operation == "term_details" and any(row["id"].upper() != clean_query.upper() for row in records):
        raise ValueError("QuickGO returned a different term.")
    truncated = len(raw_results) > len(records) or payload.get("numberOfHits", 0) > len(records)
    return {
        "database": "quickgo",
        "query": clean_query,
        "operation": clean_operation,
        "record_count": len(records),
        "records": records,
        "provenance": response_provenance(url, clean_operation),
        "retrieval_status": page_status(records, truncated=truncated),
        "warnings": [],
    }


def _normalize_quickgo_record(item: dict[str, Any], operation: str, taxid: int | None) -> dict[str, Any]:
    if operation == "annotation_search":
        required_id(item.get("geneProductId"), "QuickGO")
        term = required_id(item.get("goId"), "QuickGO")
        identifier = required_id(item.get("id") or term, "QuickGO")
    elif operation == "gene_product_search":
        identifier = required_id(item.get("id") or item.get("geneProductId"), "QuickGO")
        term = None
    else:
        identifier = term = required_id(item.get("id") or item.get("goId"), "QuickGO")
    if term is not None and not GO_ID.fullmatch(term):
        raise ValueError("QuickGO returned an invalid term identifier.")
    if taxid is not None and str(item.get("taxonId")) != str(taxid):
        raise ValueError("QuickGO did not confirm the requested taxon.")
    definition = item.get("definition")
    if isinstance(definition, dict):
        definition = definition.get("text")
    record = {
        "id": identifier,
        "name": item.get("name") or item.get("goName") or item.get("symbol"),
        "definition": definition,
        "aspect": item.get("aspect"),
        "gene_product_id": item.get("geneProductId"),
        "go_id": item.get("goId"),
        "taxid": item.get("taxonId"),
        "evidence_code": item.get("evidenceCode"),
        "qualifier": item.get("qualifier"),
        "reference": item.get("reference"),
    }
    return {key: value for key, value in record.items() if value not in (None, "", [])}
