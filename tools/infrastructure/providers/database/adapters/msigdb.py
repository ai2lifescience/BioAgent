"""Read named gene sets from MSigDB and return a bounded set of members."""

from __future__ import annotations

import re
from typing import Any

import requests

from ..contracts import UnsupportedQuery
from ....tool_support.http import request_http, response_provenance

_ARCHIVE = "https://data.broadinstitute.org/gsea-msigdb/msigdb/release"
_SITE = "https://www.gsea-msigdb.org/gsea/msigdb"
_HOSTS = {"www.gsea-msigdb.org", "data.broadinstitute.org"}
_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,199}")
_COLLECTIONS = {"mirdb": "C3:MIR:MIRDB", "gtrd": "C3:TFT:GTRD"}
_BUNDLES = {"mirdb": "c3.mir.mirdb", "gtrd": "c3.tft.gtrd", "membership": "c6.all"}
_MIRDB_REFERENCE = "31504780"


def symbols(values: list[str]) -> list[str]:
    clean = list(dict.fromkeys(v.strip() for v in values))
    if not 1 <= len(clean) <= 25 or any(not _NAME.fullmatch(v) for v in clean):
        raise UnsupportedQuery("Provide 1 to 25 gene symbols without option labels.")
    return clean


def _read(url: str) -> dict[str, Any]:
    response = request_http(
        "GET", url, allowed_hosts=_HOSTS, max_response_bytes=4 * 1024**2
    )
    payload = response.json()
    if (
        not isinstance(payload, dict)
        or not payload
        or not all(isinstance(v, dict) for v in payload.values())
    ):
        raise ValueError("Invalid MSigDB JSON response.")
    return payload


def archive(collection: str, release: str) -> tuple[str, dict[str, Any]]:
    """Collection and release come from adapter constants, never raw user input."""
    url = f"{_ARCHIVE}/{release}/{collection}.v{release}.json"
    return url, _read(url)


def _set_name(query: str, operation: str) -> str:
    name = query.strip().upper()
    if operation == "gtrd" and not name.endswith("_TARGET_GENES"):
        name += "_TARGET_GENES"
    if operation == "mirdb":
        name = name.removeprefix("HSA-").replace("-", "_")
        name = re.sub(r"^MIR_(?=\d)", "MIR", name)
    if not _NAME.fullmatch(name):
        raise UnsupportedQuery(
            "Use one MSigDB set name or a single factor or miRNA identifier."
        )
    return name


def _load_set(name: str, operation: str, release: str | None, mouse: bool):
    if mouse:
        if release and release not in {"2023.2.Mm", "2024.1.Mm"}:
            raise UnsupportedQuery(
                "Mouse phenotype archives support 2023.2.Mm and 2024.1.Mm."
            )
        version = release or "2023.2.Mm"
        return (*archive("m5.mpt", version), version)
    if release and not (operation == "mirdb" and release.lower().lstrip("v") == "6.0"):
        if release != "2023.2.Hs":
            raise UnsupportedQuery(
                "Use 2023.2.Hs for archived C6 and C3 data, or omit release for a live set."
            )
        return (*archive(_BUNDLES[operation], release), release)
    url = f"{_SITE}/human/geneset/{name}.json"
    try:
        data = _read(url)
    except requests.HTTPError as exc:
        response = exc.response
        if response is None or not (
            response.status_code == 404
            or (response.status_code == 400 and response.url == f"{_SITE}/no_such_gene_set.jsp")
        ):
            raise
        data = {}
    if data and {key.upper() for key in data} != {name}:
        raise ValueError("MSigDB returned a different set.")
    return url, data, "live"


def query_msigdb(
    query: str,
    max_results: int = 5,
    operation: str | None = None,
    taxid: int | None = None,
    release: str | None = None,
    candidates: list[str] | None = None,
) -> dict[str, Any]:
    operation = operation or "membership"
    if operation not in _BUNDLES:
        raise UnsupportedQuery("MSigDB supports membership, gtrd and mirdb.")
    name = _set_name(query, operation)
    mouse = name.startswith("MP_")
    if mouse and operation != "membership":
        raise UnsupportedQuery("Mouse phenotype sets use membership.")
    species = 10090 if mouse else 9606
    if taxid is not None and taxid != species:
        raise UnsupportedQuery(
            "Use a human set or a mouse MP_ phenotype set with the corresponding taxid."
        )
    filters = symbols(candidates) if candidates is not None else None
    url, data, version = _load_set(name, operation, release, mouse)
    provenance = {
        **response_provenance(url, operation),
        "source": "MSigDB",
        "release": version,
        "set": name,
        "taxid": species,
    }
    result = dict(
        database="msigdb", query=query, operation=operation, provenance=provenance
    )
    entry = next((v for k, v in data.items() if k.upper() == name), None)
    if entry is None:
        return dict(
            **result,
            records=[],
            record_count=0,
            retrieval_status="no_match",
            warnings=[
                "Set unavailable in this collection. Candidate membership is unknown."
            ],
        )
    collection = entry.get("collection")
    expected = "M5:MPT" if mouse else _COLLECTIONS.get(operation)
    if not isinstance(collection, str) or not collection or (expected and collection != expected):
        raise ValueError("MSigDB collection does not match the requested source.")
    genes = entry.get("geneSymbols")
    if (
        not isinstance(genes, list)
        or not genes
        or not all(isinstance(g, str) and g for g in genes)
    ):
        raise ValueError("MSigDB did not supply a valid gene set.")
    provenance.update(
        collection=collection,
        systematic_id=entry.get("systematicName"),
        set_size=len(genes),
    )
    if collection == "C3:MIR:MIRDB":
        # The release is documented at collection level. A changed publication
        # must be checked before we attribute a new set to the same release.
        provenance["collection_reference"] = f"{_SITE}/collections.jsp"
        provenance["pmid"] = str(entry.get("pmid") or "")
        if provenance["pmid"] != _MIRDB_REFERENCE:
            return dict(
                **result,
                record_count=0,
                records=[],
                retrieval_status="version_mismatch",
                warnings=["Cannot confirm the MSigDB miRDB collection reference."],
            )
        provenance["upstream_release"] = "miRDB 6.0"
        provenance["release_basis"] = "MSigDB collection documentation and cited publication"
    if filters:
        provenance["candidates"] = filters
        allowed = {s.casefold() for s in filters}
        genes = [g for g in genes if g.casefold() in allowed]
    public_url = f"{_SITE}/{'mouse' if mouse else 'human'}/geneset/{name}"
    records = [
        {
            "symbol": gene,
            "set": name,
            "collection": collection,
            "taxid": species,
            "id": f"MSigDB:{name}:{gene}",
            "url": public_url,
            "source": "MSigDB",
        }
        for gene in genes[:max_results]
    ]
    status = (
        "partial" if len(genes) > max_results else "matched" if records else "no_match"
    )
    return dict(
        **result,
        record_count=len(records),
        records=records,
        retrieval_status=status,
        warnings=[]
        if records
        else [
            "No candidate matched this set by symbol. Check source version and aliases."
        ],
    )
