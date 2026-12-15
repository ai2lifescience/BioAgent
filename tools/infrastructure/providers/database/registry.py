"""Supported database operations, aliases and optional request filters."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from tools.infrastructure.providers.pdb.client import normalize_pdb_id, query_pdb

from .adapters.alphafold import query_alphafold
from .adapters.clinvar import query_clinvar
from .adapters.ensembl import query_ensembl
from .adapters.interpro import OPERATION_ALIASES, query_interpro
from .adapters.kegg import ALLOWED_OPERATIONS as KEGG_OPERATIONS, query_kegg
from .adapters.msigdb import query_msigdb
from .adapters.quickgo import ALLOWED_OPERATIONS as QUICKGO_OPERATIONS, query_quickgo
from .adapters.uniprot import search_uniprot
from .contracts import UnsupportedQuery


DatabaseName = Literal["uniprot", "interpro", "kegg", "quickgo", "pdb", "alphafold", "ensembl", "msigdb", "clinvar"]


@dataclass(frozen=True)
class Provider:
    lookup: Callable[..., dict[str, Any]]
    operations: tuple[str, ...]
    filters: tuple[str, ...] = ()
    aliases: Mapping[str, str] = field(default_factory=dict)

    def validate(self, operation: str | None, filters: dict[str, Any]) -> str | None:
        if operation is not None:
            operation = self.aliases.get(operation, operation)
            if operation not in self.operations:
                raise UnsupportedQuery(f"Supported operations are {', '.join(self.operations)}.")
        unsupported = filters.keys() - self.filters
        if unsupported:
            raise UnsupportedQuery(f"Unsupported filters for this source include {', '.join(sorted(unsupported))}.")
        return operation


def _pdb_metadata(query: str, *, max_results: int, operation: str | None) -> dict[str, Any]:
    if operation == "entry_details":
        try:
            query = normalize_pdb_id(query)
        except ValueError as exc:
            raise UnsupportedQuery(str(exc)) from exc
    return query_pdb(query, max_results=max_results, operation=operation)


PROVIDERS: dict[str, Provider] = {
    "uniprot": Provider(search_uniprot, ("search",), ("taxid",)),
    "interpro": Provider(
        query_interpro, ("entry_details", "entry_search", "protein_domains"), aliases=OPERATION_ALIASES
    ),
    "kegg": Provider(query_kegg, tuple(sorted(KEGG_OPERATIONS))),
    "quickgo": Provider(query_quickgo, tuple(sorted(QUICKGO_OPERATIONS)), ("taxid",)),
    "pdb": Provider(
        _pdb_metadata, ("search", "entry_details"), aliases={"entry": "entry_details", "details": "entry_details"}
    ),
    "alphafold": Provider(query_alphafold, ("prediction_lookup",)),
    "ensembl": Provider(query_ensembl, ("location",), ("taxid", "release", "candidates")),
    "msigdb": Provider(query_msigdb, ("membership", "gtrd", "mirdb"), ("taxid", "release", "candidates")),
    "clinvar": Provider(query_clinvar, ("summary",)),
}
