"""Human chromosome-band lookup via Ensembl-derived, versioned MSigDB C1 data."""

from __future__ import annotations

import re
from typing import Any

from .msigdb import archive, symbols
from ..contracts import UnsupportedQuery
from ....tool_support.http import response_provenance

_RELEASES = {
    "110": "2023.2.Hs",
    "112": "2024.1.Hs",
    "114": "2025.1.Hs",
    "116": "2026.2.Hs",
}
_BAND = re.compile(r"(?:chr)?(\d{1,2}|X|Y)([pq]\d+)", re.I)


def query_ensembl(
    query: str,
    max_results: int = 5,
    operation: str | None = None,
    taxid: int | None = None,
    release: str | None = None,
    candidates: list[str] | None = None,
) -> dict[str, Any]:
    if operation not in (None, "location") or taxid not in (None, 9606):
        raise UnsupportedQuery("Ensembl location supports human chromosome bands.")
    version = release or "116"
    if version not in _RELEASES:
        raise UnsupportedQuery(
            "Available Ensembl gene annotation releases: " + ", ".join(_RELEASES)
        )
    band = _BAND.fullmatch(query.strip())
    if not band and candidates is not None:
        raise UnsupportedQuery(
            "Use a band with candidates, or comma-separated gene symbols without candidates."
        )
    requested = symbols(candidates) if candidates is not None else None
    if not band:
        requested = symbols(query.split(","))
    wanted = {s.casefold() for s in requested} if requested else set()
    band_name = "chr" + "".join(band.groups()).lower() if band else None
    url, data = archive("c1.all", _RELEASES[version])
    provenance = {
        **response_provenance(url, "location"),
        "source": "Ensembl via MSigDB C1",
        "release": version,
        "msigdb_release": _RELEASES[version],
        "taxid": 9606,
    }
    if requested:
        provenance["candidates"] = requested
    result = dict(
        database="ensembl", query=query, operation="location", provenance=provenance
    )
    records = []
    for label, item in data.items():
        if band_name and label.casefold() != band_name:
            continue
        if item.get("collection") != "C1" or not str(
            item.get("exactSource", "")
        ).startswith(f"Ensembl {version} "):
            return dict(
                **result,
                records=[],
                record_count=0,
                retrieval_status="version_mismatch",
                warnings=["Unverified release in the positional collection."],
            )
        genes = item.get("geneSymbols")
        if not isinstance(genes, list) or not all(
            isinstance(s, str) and s for s in genes
        ):
            raise ValueError("Invalid positional gene set.")
        for gene in genes:
            if wanted and gene.casefold() not in wanted:
                continue
            records.append(
                {
                    "id": f"Ensembl:{version}:{label}:{gene}",
                    "symbol": gene,
                    "band": label,
                    "source": provenance["source"],
                    "url": url,
                    "taxid": 9606,
                }
            )
    status = "matched" if records else "no_match"
    if len(records) > max_results or (
        not band and records and wanted - {r["symbol"].casefold() for r in records}
    ):
        status = "partial"
    return dict(
        **result,
        records=records[:max_results],
        record_count=min(len(records), max_results),
        retrieval_status=status,
        warnings=[] if records else ["No matching symbols in these reference bands."],
    )
