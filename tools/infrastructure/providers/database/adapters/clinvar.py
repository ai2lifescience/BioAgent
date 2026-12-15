"""Public ClinVar catalogue metadata for a supplied numeric record identifier."""

from __future__ import annotations

import re
from typing import Any

from ..contracts import UnsupportedQuery
from ....tool_support.http import request_http, response_provenance

_ENDPOINT = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"


def query_clinvar(
    query: str, max_results: int = 5, operation: str | None = None
) -> dict[str, Any]:
    if operation not in (None, "summary") or not re.fullmatch(
        r"[1-9][0-9]{0,11}", query
    ):
        raise UnsupportedQuery("ClinVar summary requires one numeric record ID.")
    response = request_http(
        "GET",
        _ENDPOINT,
        allowed_hosts={"eutils.ncbi.nlm.nih.gov"},
        params={"db": "clinvar", "id": query, "retmode": "json"},
    )
    result = response.json()["result"]
    records = []
    if result.get("uids") != []:
        if result.get("uids") != [query]:
            raise ValueError("ClinVar record ID mismatch.")
        entry = result[query]
        if str(entry.get("uid")) != query:
            raise ValueError("ClinVar record ID mismatch.")
        if entry.get("error"):
            raise ValueError("ClinVar could not provide a summary for this ID.")
        record = {
            key: entry.get(key)
            for key in ("accession", "accession_version", "title", "record_status")
        }
        if not all(isinstance(record[k], str) and record[k].strip() for k in ("accession", "title")):
            raise ValueError("Incomplete ClinVar record metadata.")
        records.append(
            {
                **record,
                "id": f"ClinVar:{query}",
                "source": "ClinVar",
                "url": f"https://www.ncbi.nlm.nih.gov/clinvar/variation/{query}/",
            }
        )
    return dict(
        database="clinvar",
        query=query,
        operation="summary",
        records=records,
        record_count=len(records),
        provenance=response_provenance(_ENDPOINT, "summary"),
    )
