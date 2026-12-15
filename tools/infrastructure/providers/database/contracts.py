"""JSON contracts shared by database adapters and metadata consumers."""

from __future__ import annotations

from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator


class UnsupportedQuery(ValueError):
    """The requested combination cannot be answered by this provider."""


RetrievalStatus = Literal["matched", "no_match", "partial", "version_mismatch", "unsupported_query"]


def response_object(value: object, source: str) -> dict[str, Any]:
    """A successful HTTP response can still contain an error document."""
    if not isinstance(value, dict) or not value or value.get("error") or value.get("errors"):
        raise ValueError(f"{source} returned an empty or invalid response object.")
    return value


def response_rows(value: object, source: str) -> list[dict[str, Any]]:
    """An explicit empty array is a valid search result. Malformed rows are errors."""
    if not isinstance(value, list):
        raise ValueError(f"{source} did not return a result array.")
    for row in value:
        response_object(row, source)
    return value


def required_id(value: object, source: str) -> str:
    if not isinstance(value, str) or not value.strip() or any(char.isspace() for char in value):
        raise ValueError(f"{source} returned a missing or invalid record identifier.")
    return value


def page_status(records: list, *, truncated: bool = False) -> RetrievalStatus:
    if truncated:
        return "partial"
    return "matched" if records else "no_match"


class LookupPage(BaseModel):
    """One normalized response. Records retain their source-specific JSON fields."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    database: str
    query: str
    operation: str | None = None
    records: list[dict[str, JsonValue]] = Field(max_length=25)
    record_count: int = Field(default_factory=lambda data: len(data["records"]), ge=0, le=25)
    retrieval_status: RetrievalStatus = Field(default_factory=lambda data: page_status(data["records"]))
    provenance: dict[str, JsonValue] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_records(self) -> Self:
        response_rows(self.records, self.database)
        if self.record_count != len(self.records):
            raise ValueError("record_count must equal the number of returned records.")
        if self.retrieval_status == "matched" and not self.records:
            raise ValueError("A matched response must include a record.")
        if self.retrieval_status in {"no_match", "unsupported_query"} and self.records:
            raise ValueError("This retrieval status cannot carry records.")
        return self
