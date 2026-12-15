"""Offline database routing, transport and strict SDK boundary checks."""

from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import Mock, patch

import requests
from agents.tool_context import ToolContext
from pydantic import ValidationError

from harness.context import AgentRunContext
from harness.sessions import SessionMetadata
from tools.function_tools.biology.database_lookup import LookupResult, _operation, database_lookup
from tools.infrastructure.providers.database.registry import PROVIDERS, Provider
from tools.infrastructure.providers.database.service import search_bio_database_tool
from tools.infrastructure.tool_support.artifacts import load_evidence
from tools.infrastructure.tool_support.context import OperationContext
from tools.infrastructure.tool_support.results import FunctionResult


def response(data, status=200, **headers) -> requests.Response:
    result = requests.Response()
    result.status_code = status
    result.headers.update(headers)
    result._content = data if isinstance(data, bytes) else json.dumps(data).encode()
    result._content_consumed = True
    return result


class DatabaseContracts(TestCase):
    def setUp(self):
        self.enterContext(patch("requests.sessions.Session.request", side_effect=AssertionError("Network access")))
        self.request = self.enterContext(patch("requests.request", side_effect=AssertionError("Unexpected request")))
        self.enterContext(patch("tools.infrastructure.providers.database.adapters.kegg._throttle"))

    def reply(self, *responses):
        self.request.side_effect = responses

    def lookup(self, database, query, **kwargs):
        envelope = _operation(context=None, database=database, query=query, **kwargs)
        result = FunctionResult[LookupResult].model_validate(envelope)
        self.assertEqual(result.status, "ok")
        self.assertEqual(result.files, [])
        return result.data

    def test_registered_sources_are_discoverable(self):
        schema = database_lookup.params_json_schema
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(set(schema["properties"]["database"]["enum"]), set(PROVIDERS))
        self.assertEqual(set(schema["required"]), set(schema["properties"]))
        help_text = schema["properties"]["operation"]["description"]
        for provider in PROVIDERS.values():
            for operation in provider.operations:
                self.assertIn(operation, help_text)

    def test_existing_sources_and_defaults(self):
        cases = [
            ("uniprot", "fixture", {"results": [{"primaryAccession": "P69905"}]}, "search"),
            ("interpro", "IPR000001", {"metadata": {"accession": "IPR000001"}}, "entry_details"),
            ("quickgo", "GO:0008150", {"results": [{"id": "GO:0008150"}]}, "term_details"),
            ("kegg", "hsa:10458", b"ENTRY       hsa:10458\n///\n", "get"),
            ("pdb", "1ABC", {"struct": {"title": "Test"}}, "entry_details"),
            ("alphafold", "P69905", [{"entryId": "AF-P69905-F1"}], "prediction_lookup"),
        ]
        for source, query, data, operation in cases:
            with self.subTest(database=source):
                self.reply(response(data))
                page = self.lookup(source, query)
                self.assertEqual((page.operation, page.record_count, page.retrieval_status), (operation, 1, "matched"))
                self.assertEqual(page.provenance["operation"], operation)
                self.assertTrue(page.provenance["endpoint"].startswith("https://"))
                self.assertTrue(page.provenance["retrieved_at"])

    def test_new_sources_are_dispatched_with_their_own_filters(self):
        self.reply(
            response(
                {"chr1p12": {"collection": "C1", "exactSource": "Ensembl 110 fixture", "geneSymbols": ["ONE", "TWO"]}}
            ),
            response({"FIXTURE": {"collection": "C6", "geneSymbols": ["ONE", "TWO"]}}),
            response({"result": {"uids": ["123"], "123": {"uid": "123", "accession": "DEMO", "title": "Fixture"}}}),
        )
        band = self.lookup("ensembl", "1p12", taxid=9606, candidates=["TWO"], release="110")
        self.assertEqual([row["symbol"] for row in band.records], ["TWO"])
        membership = self.lookup("msigdb", "fixture", candidates=["ONE"])
        self.assertEqual([row["symbol"] for row in membership.records], ["ONE"])
        summary = self.lookup("clinvar", "123")
        self.assertEqual(summary.records[0]["accession"], "DEMO")
        self.assertEqual(self.request.call_args.kwargs["params"]["id"], "123")

    def test_invalid_combinations_never_issue_requests(self):
        cases = [
            ("uniprot", "fixture", {"operation": "entry_details"}),
            ("uniprot", "fixture", {"taxid": 0}),
            ("uniprot", "fixture", {"release": "123"}),
            ("interpro", "IPR000001", {"operation": "protein_domains"}),
            ("interpro", "fixture", {"operation": "unknown"}),
            ("interpro", "fixture", {"taxid": 9606}),
            ("quickgo", "GO:0008150", {"taxid": 9606}),
            ("quickgo", "fixture", {"taxid": 9606, "operation": "term_search"}),
            ("kegg", "fixture", {"candidates": ["one"]}),
            ("kegg", "entry/../other", {}),
            ("kegg", "entry/format", {}),
            ("pdb", "unknown", {"operation": "entry"}),
            ("pdb", "1ABC", {"taxid": 9606}),
            ("alphafold", "P69905", {"operation": "download"}),
            ("alphafold", "invalid", {}),
            ("ensembl", "1p12", {"candidates": ["X"] * 26}),
            ("ensembl", "1p12", {"taxid": 10090}),
            ("msigdb", "demo", {"candidates": []}),
            ("msigdb", "demo", {"release": " "}),
            ("clinvar", "123", {"taxid": 9606}),
            ("clinvar", "abc", {}),
        ]
        for source, query, filters in cases:
            with self.subTest(database=source, query=query, filters=filters):
                page = self.lookup(source, query, **filters)
                self.assertEqual(page.retrieval_status, "unsupported_query")
                self.assertEqual(page.records, [])
                self.assertTrue(page.warnings)
                self.assertNotIn("retrieved_at", page.provenance)
        self.request.assert_not_called()

    def test_explicit_operation_and_filters_are_applied(self):
        self.reply(
            response({"results": []}),
            response({"results": []}),
            response(
                {"results": [{"primaryAccession": "P69905", "organism": {"taxonId": 9606}}]},
                **{"X-UniProt-Release": "fixture", "X-Total-Results": "2"},
            ),
        )
        page = self.lookup("interpro", "IPR000001", operation="entry-search")
        self.assertEqual(page.operation, "entry_search")
        self.assertEqual(self.request.call_args.kwargs["params"]["search"], "IPR000001")
        page = self.lookup("quickgo", "fixture", operation="annotation_search", taxid=9606)
        self.assertEqual(self.request.call_args.kwargs["params"]["taxonId"], 9606)
        page = self.lookup("uniprot", "one OR two", max_results=1, taxid=9606)
        self.assertEqual(self.request.call_args.kwargs["params"]["query"], "(one OR two) AND (organism_id:9606)")
        self.assertEqual(page.provenance["requested_filters"], {"taxid": 9606})
        self.assertEqual(page.provenance["release"], "fixture")
        self.assertEqual(page.records[0]["taxid"], 9606)
        self.assertEqual(page.retrieval_status, "partial")

    def test_kegg_only_projects_bounded_metadata(self):
        self.reply(response(b"ENTRY       first\nAASEQ       omit\n            omit\n///\nENTRY       second\n///\n"))
        page = self.lookup("kegg", "first+second", max_results=1)
        self.assertEqual(page.records, [{"entry": "first"}])
        self.assertEqual(page.retrieval_status, "partial")
        self.assertNotIn("raw_text", page.model_dump())
        self.assertNotIn("omit", page.model_dump_json())

    def test_successful_http_error_documents_and_missing_ids_cannot_be_cited(self):
        error = {"error": "fixture"}
        cases = [
            ("uniprot", "fixture", None, [error, {"results": [{}]}, {"results": [{"uniProtkbId": "name"}]}]),
            ("interpro", "fixture", None, [error, {"results": [{}]}, {"metadata": {"name": "name"}}]),
            ("quickgo", "fixture", None, [error, {"results": [{}]}, {"results": [{"name": "name"}]}]),
            ("quickgo", "fixture", "annotation_search", [{"results": [{"goId": "GO:0008150"}]}]),
            ("quickgo", "fixture", "gene_product_search", [{"results": [{"symbol": "fixture"}]}]),
            ("alphafold", "P69905", None, [error, [{}], [error], [{"gene": "fixture"}]]),
            ("pdb", "fixture", None, [error, {"result_set": [{}]}, {"result_set": [{"score": 1}]}]),
            ("pdb", "1ABC", None, [error, [{}], {"struct": {}}]),
            ("kegg", "fixture", "get", [error, [{}], b"NAME        missing entry\n///\n"]),
            ("kegg", "fixture", "info", [error, [{}]]),
            ("kegg", "fixture", "find", [error, b"unexpected text"]),
        ]
        with patch("tools.function_tools.biology.database_lookup.write_json") as write:
            for source, query, operation, bodies in cases:
                for body in bodies:
                    with self.subTest(source=source, operation=operation, body=body):
                        self.reply(response(body))
                        with self.assertRaises(ValueError):
                            self.lookup(source, query, operation=operation, export_evidence=True)
            write.assert_not_called()

    def test_exact_lookups_reject_a_different_record(self):
        for source, query, body in (
            ("alphafold", "P69905", [{"entryId": "AF-P0A7V8-F1"}]),
            ("interpro", "IPR000001", {"metadata": {"accession": "IPR000002"}}),
            ("quickgo", "GO:0008150", {"results": [{"id": "GO:0008151"}]}),
            ("pdb", "1ABC", {"rcsb_id": "2ABC", "struct": {"title": "fixture"}}),
        ):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.reply(response(body))
                self.lookup(source, query)

    def test_taxon_filter_requires_confirmation_by_each_record(self):
        for taxon in (None, 10090):
            fields = {} if taxon is None else {"taxonId": taxon}
            self.reply(
                response({"results": [{"primaryAccession": "P69905", "organism": fields}]}),
                response({"results": [{"id": "fixture", **fields}]}),
            )
            with self.assertRaisesRegex(ValueError, "taxon"):
                self.lookup("uniprot", "fixture", taxid=9606)
            with self.assertRaisesRegex(ValueError, "taxon"):
                self.lookup("quickgo", "fixture", operation="gene_product_search", taxid=9606)

    def test_missing_or_unknown_review_status_is_not_an_unreviewed_record(self):
        self.reply(
            response(
                {
                    "results": [
                        {"primaryAccession": "P69905"},
                        {"primaryAccession": "P69905", "entryType": "unknown"},
                        {"primaryAccession": "P69905", "entryType": "UniProtKB reviewed (Swiss-Prot)"},
                        {"primaryAccession": "P69905", "entryType": "UniProtKB unreviewed (TrEMBL)"},
                    ]
                }
            )
        )
        page = self.lookup("uniprot", "fixture")
        self.assertEqual([row["reviewed"] for row in page.records], [None, None, True, False])

    def test_no_match_and_transport_failures_are_distinct(self):
        self.reply(
            response(b"", 204),
            response(b"", 404),
            response(b"", 204),
            response(b"", 404),
            response({"results": []}),
            requests.Timeout("offline"),
            response(b"malformed"),
        )
        for source, query in (
            ("pdb", "fixture"),
            ("pdb", "1ABC"),
            ("interpro", "fixture"),
            ("alphafold", "P69905"),
            ("uniprot", "fixture"),
        ):
            page = self.lookup(source, query)
            self.assertEqual(page.retrieval_status, "no_match")
            self.assertEqual(page.records, [])
        with self.assertRaises(requests.Timeout):
            self.lookup("uniprot", "fixture")
        with self.assertRaises(requests.JSONDecodeError):
            self.lookup("uniprot", "fixture")

    def test_release_mismatch_is_preserved_and_does_not_export_evidence(self):
        self.reply(response({"chr1p12": {"collection": "C1", "exactSource": "unverified"}}))
        page = self.lookup("ensembl", "1p12", candidates=["X"], release="110", export_evidence=True)
        self.assertEqual(page.retrieval_status, "version_mismatch")
        self.assertEqual(page.provenance["release"], "110")
        self.assertEqual(page.provenance["requested_filters"], {"release": "110", "candidates": ["X"]})
        self.assertFalse(page.records)

    def test_provider_contract_rejects_inconsistent_or_extra_fields(self):
        valid = dict(
            database="uniprot",
            query="fixture",
            operation="search",
            records=[],
            record_count=0,
            provenance={"operation": "search", "endpoint": "https://example.invalid", "retrieved_at": "now"},
        )
        for changes in (
            {"record_count": 1},
            {"retrieval_status": "matched"},
            {"raw_text": "unexpected"},
            {"retrieval_status": "unknown"},
            {"records": [{}], "record_count": 1},
            {"records": [{"error": "bad response"}], "record_count": 1},
            {"records": [{}], "record_count": 1, "retrieval_status": "no_match"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValidationError):
                LookupResult.model_validate({**valid, **changes})
        for changes in (
            {"database": "other"},
            {"operation": "details"},
            {"provenance": {}},
            {"records": [{"id": "a"}, {"id": "b"}], "record_count": 2},
        ):
            provider = Provider(Mock(return_value={**valid, **changes}), ("search",))
            with self.subTest(changes=changes), patch.dict(PROVIDERS, uniprot=provider), self.assertRaises(ValueError):
                search_bio_database_tool("uniprot", "fixture", max_results=1)


class DatabaseBoundary(IsolatedAsyncioTestCase):
    async def test_sdk_export_is_opt_in_and_consumable_by_evidence_tools(self):
        async def calculate(handler, arguments, metadata, name):
            return handler(context=OperationContext(name, metadata), **arguments)

        with (
            TemporaryDirectory() as folder,
            patch("isolation.isolated_execution", return_value=False),
            patch("tools.infrastructure.tool_support.operations.calculate", calculate),
            patch("requests.sessions.Session.request", side_effect=AssertionError("Network access")),
            patch(
                "requests.request",
                side_effect=[response({"results": [{"primaryAccession": "P69905"}]}) for _ in range(2)],
            ),
        ):
            metadata = {"session_dir": folder}
            context = AgentRunContext(
                session=SessionMetadata(session_id="database", metadata={"run": metadata}), model_key="fixture"
            )
            for export in (False, True):
                args = {"database": "uniprot", "query": "fixture"}
                if export:
                    args["export_evidence"] = True
                encoded = json.dumps(args)
                wrapper = ToolContext(
                    context=context, tool_name="database_lookup", tool_call_id="lookup", tool_arguments=encoded
                )
                result = await database_lookup.on_invoke_tool(wrapper, encoded)
                envelope = FunctionResult[LookupResult].model_validate_json(str(result))
                self.assertEqual(envelope.status, "ok")
                self.assertEqual(len(envelope.files), int(export))
                self.assertNotIn(folder, str(result))
                if export:
                    path = envelope.files[0].path
                    self.assertFalse(Path(path).is_absolute())
                    self.assertEqual(path, envelope.data.evidence_path)
                    sources = load_evidence(OperationContext("database_lookup", metadata), [path])
                    self.assertEqual(len(sources), 1)
                    self.assertEqual(sources[0].source, "uniprot")
                    self.assertIn("P69905", sources[0].text)
                    self.assertEqual(sources[0].retrieved_at, envelope.data.provenance["retrieved_at"])
                else:
                    self.assertIsNone(envelope.data.evidence_path)
