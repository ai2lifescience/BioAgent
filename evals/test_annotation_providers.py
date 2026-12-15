"""Contract tests for public catalogue queries. Uses no real biological records."""

from __future__ import annotations

from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

import requests

from isolation.provider_policy import validate
from tools.infrastructure.providers.database.service import (
    search_bio_database_tool as lookup,
)
from tools.infrastructure.tool_support.evidence import EvidenceCollector


class AnnotationAdapters(TestCase):
    def setUp(self):
        self.enterContext(
            patch(
                "requests.sessions.Session.request",
                side_effect=AssertionError("Unexpected network"),
            )
        )
        self.read = self.enterContext(
            patch("tools.infrastructure.providers.database.adapters.msigdb._read")
        )

    def test_candidate_filter_is_applied_before_limit(self):
        self.read.return_value = {
            "DEMO": {"collection": "C6", "geneSymbols": ["First", "Second", "Third"]}
        }
        page = lookup("msigdb", "demo", candidates=["third"], max_results=1)
        self.assertEqual(page["retrieval_status"], "matched")
        self.assertEqual(page["records"][0]["symbol"], "Third")
        self.assertEqual(page["provenance"]["set_size"], 3)
        self.assertEqual(
            lookup("msigdb", "demo", max_results=2)["retrieval_status"], "partial"
        )
        empty = lookup("msigdb", "demo", candidates=["Missing"])
        self.assertEqual(
            (empty["retrieval_status"], empty["record_count"]), ("no_match", 0)
        )
        evidence = EvidenceCollector().collect(
            [dict(tool="database_lookup", result=empty, status="ok")]
        )
        self.assertEqual(evidence["outputs"][0]["retrieval_status"], "no_match")
        self.assertEqual(evidence["outputs"][0]["provenance"]["set_size"], 3)

    def test_distinguish_invalid_query_from_malformed_provider_payload(self):
        for kwargs in (
            dict(query="demo", release="unknown"),
            dict(query="../other"),
            dict(query="MP_DEMO", taxid=9606),
            dict(query="demo", candidates=["A label"]),
        ):
            self.assertEqual(
                lookup("msigdb", **kwargs)["retrieval_status"], "unsupported_query"
            )
        self.read.assert_not_called()
        self.read.return_value = {"DEMO": {"collection": "C6", "geneSymbols": "VALUE"}}
        with self.assertRaisesRegex(ValueError, "valid gene set"):
            lookup("msigdb", "demo")
        self.read.return_value = {
            "DEMO_TARGET_GENES": {"collection": "C6", "geneSymbols": ["A"]}
        }
        with self.assertRaisesRegex(ValueError, "collection"):
            lookup("msigdb", "demo", operation="gtrd")

    def test_c3_sources_and_mouse_set_have_explicit_provenance(self):
        for query, name, op, collection, taxid in (
            ("Factor", "FACTOR_TARGET_GENES", "gtrd", "C3:TFT:GTRD", 9606),
            ("hsa-miR-0000-1p", "MIR0000_1P", "mirdb", "C3:MIR:MIRDB", 9606),
            ("MP_DEMO", "MP_DEMO", "membership", "M5:MPT", 10090),
        ):
            with self.subTest(query=query):
                self.read.return_value = {
                    name: {"collection": collection, "geneSymbols": ["Sample"], "pmid": "31504780"}
                }
                page = lookup(
                    "msigdb", query, operation=op, taxid=taxid, candidates=["Sample"]
                )
                self.assertEqual(page["retrieval_status"], "matched")
                self.assertEqual(page["provenance"]["collection"], collection)
                self.assertEqual(page["records"][0]["taxid"], taxid)
                self.assert_allowed(page["provenance"]["endpoint"])
                if op == "mirdb":
                    self.assertEqual(
                        page["provenance"]["upstream_release"], "miRDB 6.0"
                    )

    def test_unknown_mirdb_reference_does_not_claim_a_verified_version(self):
        self.read.return_value = {
            "MIR0000_1P": {"collection": "C3:MIR:MIRDB", "geneSymbols": ["Sample"], "pmid": "other"}
        }
        page = lookup("msigdb", "MIR0000_1P", operation="mirdb", release="6.0")
        self.assertEqual((page["retrieval_status"], page["records"]), ("version_mismatch", []))
        self.assertNotIn("upstream_release", page["provenance"])

    def test_distinguish_a_missing_set_from_an_unexpected_service_error(self):
        site = "https://www.gsea-msigdb.org/gsea/msigdb"
        for code, path, missing in (
            (404, "/human/geneset/DEMO.json", True),
            (400, "/no_such_gene_set.jsp", True),
            (400, "/human/geneset/DEMO.json", False),
            (503, "/no_such_gene_set.jsp", False),
        ):
            with self.subTest(code=code, path=path):
                response = requests.Response()
                response.status_code = code
                response.url = site + path
                self.read.side_effect = requests.HTTPError(response=response)
                if missing:
                    page = lookup("msigdb", "DEMO")
                    self.assertEqual((page["retrieval_status"], page["records"]), ("no_match", []))
                else:
                    with self.assertRaises(requests.HTTPError):
                        lookup("msigdb", "DEMO")
        self.read.side_effect = None
        self.read.return_value = {"OTHER": {"collection": "C6", "geneSymbols": ["Sample"]}}
        with self.assertRaisesRegex(ValueError, "different set"):
            lookup("msigdb", "DEMO")

    def test_archived_locations_validate_source_and_report_partial_results(self):
        self.read.return_value = {
            "chr1p12": {
                "collection": "C1",
                "exactSource": "Ensembl 110 public test",
                "geneSymbols": ["First", "Second"],
            }
        }
        result = lookup("ensembl", "First,unknown", release="110")
        self.assertEqual(result["retrieval_status"], "partial")
        self.assertEqual(result["records"][0]["band"], "chr1p12")
        self.assert_allowed(result["provenance"]["endpoint"])
        result = lookup(
            "ensembl", "1p12", release="110", candidates=["Other", "second"]
        )
        self.assertEqual(result["retrieval_status"], "matched")
        self.assertEqual(result["records"][0]["symbol"], "Second")
        result = lookup("ensembl", "1p12", release="112")
        self.assertEqual(
            (result["retrieval_status"], result["records"]), ("version_mismatch", [])
        )

    def test_id_lookup_rejects_wrong_record(self):
        with patch(
            "tools.infrastructure.providers.database.adapters.clinvar.request_http"
        ) as req:
            req.return_value.json.return_value = {"result": {"uids": []}}
            self.assertEqual(lookup("clinvar", "12")["retrieval_status"], "no_match")
            req.return_value.json.return_value = {
                "result": {"uids": ["12"], "12": {"uid": "13"}}
            }
            with self.assertRaisesRegex(ValueError, "mismatch"):
                lookup("clinvar", "12")

    def assert_allowed(self, url):
        validate("database_lookup", urlsplit(url), "GET", None, "")
        with self.assertRaises(ValueError):
            validate("database_lookup", urlsplit(url), "POST", "x", "")

    def test_broker_allows_only_the_declared_read_only_routes(self):
        url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=clinvar&id=12&retmode=json"
        self.assert_allowed(url)
        for case in (
            url + "&id=3",
            url + "&extra=value",
            url.replace("clinvar", "other"),
            "https://www.gsea-msigdb.org/gsea/msigdb/human/geneset/ABC.json?other=1",
            "https://data.broadinstitute.org/gsea-msigdb/msigdb/release/2023.2.Hs/c1.all.v2025.1.Hs.json",
            "https://www.gsea-msigdb.org/gsea/msigdb/human/geneset/ABC.html",
        ):
            with self.subTest(url=case), self.assertRaises(ValueError):
                validate("database_lookup", urlsplit(case), "GET", None, "")
