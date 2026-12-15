"""Dispatch a validated metadata request and normalize one provider response."""

from __future__ import annotations

from typing import Any

from .contracts import LookupPage, UnsupportedQuery
from .registry import PROVIDERS


def search_bio_database_tool(
    database: str,
    query: str,
    max_results: int = 5,
    operation: str | None = None,
    taxid: int | None = None,
    *,
    release: str | None = None,
    candidates: list[str] | None = None,
) -> dict[str, Any]:
    """Search one registered database. Transport and payload errors propagate."""
    database = database.strip().lower()
    query = query.strip()
    operation = (operation or "").strip().lower().replace("-", "_") or None
    filters = {
        key: value
        for key, value in {"taxid": taxid, "release": release, "candidates": candidates}.items()
        if value is not None
    }
    if type(max_results) is not int or not 1 <= max_results <= 25:
        raise ValueError("max_results must be an integer between 1 and 25.")

    try:
        provider = PROVIDERS.get(database)
        if not provider:
            raise UnsupportedQuery(f"Supported databases are {', '.join(PROVIDERS)}.")
        if not query:
            raise UnsupportedQuery("query must not be empty.")
        operation = provider.validate(operation, filters)
        if taxid is not None and (type(taxid) is not int or not 1 <= taxid <= 2_147_483_647):
            raise UnsupportedQuery("taxid must be a positive 32-bit integer.")
        if release is not None:
            if not release.strip():
                raise UnsupportedQuery("release must not be empty.")
            filters["release"] = release.strip()
        if candidates is not None:
            if not 1 <= len(candidates) <= 25 or any(not item.strip() for item in candidates):
                raise UnsupportedQuery("Provide between 1 and 25 non-empty candidate symbols.")
            filters["candidates"] = [item.strip() for item in candidates]
        response = provider.lookup(query, max_results=max_results, operation=operation, **filters)
    except UnsupportedQuery as exc:
        return LookupPage(
            database=database,
            query=query,
            operation=operation,
            retrieval_status="unsupported_query",
            record_count=0,
            records=[],
            warnings=[str(exc)],
            provenance={"operation": operation, "requested_filters": filters},
        ).model_dump(mode="json")

    # AlphaFold's standalone adapter also supports downloads. This route is metadata-only.
    if response.get("files"):
        raise ValueError("Metadata providers cannot return downloaded files.")
    page = LookupPage.model_validate({key: value for key, value in response.items() if key != "files"})
    if (
        page.database != database
        or page.operation not in provider.operations
        or (operation and page.operation != operation)
    ):
        raise ValueError("The response does not match the requested provider and operation.")
    if page.record_count > max_results:
        raise ValueError("The provider exceeded the requested result limit.")
    if page.retrieval_status != "unsupported_query":
        endpoint = page.provenance.get("endpoint")
        retrieved_at = page.provenance.get("retrieved_at")
        if not isinstance(endpoint, str) or not endpoint.startswith("https://"):
            raise ValueError("The provider omitted the HTTPS source endpoint.")
        if not isinstance(retrieved_at, str) or not retrieved_at:
            raise ValueError("The provider omitted the retrieval timestamp.")
        if page.provenance.get("operation") != page.operation:
            raise ValueError("The source operation does not match the returned operation.")
    if filters:
        page.provenance["requested_filters"] = filters
    return page.model_dump(mode="json")
