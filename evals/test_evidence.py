"""Offline regression tests for evidence shared across tool calls."""

from unittest import TestCase

from tools.infrastructure.tool_support.evidence import EvidenceCollector


class EvidenceCollectorTests(TestCase):
    def test_outer_and_nested_evidence_is_unique_in_first_seen_order(self):
        source = {
            "metadata": {"pmid": "42", "url": "https://example.org/42"},
            "title": "Fixture", "query_translation": "translated",
        }
        child = {
            "tool": "lookup",
            "arguments": {"terms": ["first", "second"], "source_path": "input.txt"},
            "result": {"database": "archive", "hits": [source, {"accession": "A1"}],
                       "table_path": "out.csv"},
        }
        evidence = EvidenceCollector().collect([{
            "tool": "report",
            "arguments": {"query": "first", "db": "archive", "source_path": "input.txt"},
            "result": {"records": [source]},
            "tool_calls": [child],
        }])
        self.assertEqual(evidence["tools"], ["report", "lookup"])
        self.assertEqual(evidence["query_terms"], ["first", "translated", "second"])
        self.assertEqual(evidence["databases"], ["archive"])
        self.assertEqual(evidence["files"], ["input.txt", "out.csv"])
        self.assertEqual(evidence["urls"], ["https://example.org/42"])
        self.assertEqual(evidence["record_ids"], ["PMID:42", "A1"])
        self.assertEqual([c["title"] for c in evidence["citations"]], ["Fixture"])

    def test_status_and_error_precedence_differs_for_nested_outputs(self):
        call = {
            "tool": "web_search", "status": "blocked", "error": "denied", "error_type": "RULE",
            "category": "search", "risk_level": "low",
            "result": {"status": "error", "error": "failed", "returned": 0, "truncated": False,
                       "matched_terms": [], "raw": "unprojected"},
        }
        evidence = EvidenceCollector().collect([{**call, "tool_calls": [call]}])
        common = {"tool": "web_search", "returned": 0, "truncated": False}
        self.assertEqual(evidence["outputs"], [{
            **common, "status": "blocked", "error": "denied", "matched_terms": [],
        }])
        self.assertEqual(evidence["tool_outputs"], [{
            **common, "status": "error", "error": "failed", "category": "search", "risk_level": "low",
        }])
        self.assertEqual(evidence["tool_errors"], [
            {"tool": "web_search", "error": "denied", "error_type": "RULE"},
        ])

    def test_only_outer_output_falls_back_to_arguments_when_no_fields_match(self):
        arguments = {"query": "fixture"}
        call = {"tool": "other", "arguments": arguments, "result": {"returned": 3}}
        evidence = EvidenceCollector().collect([{**call, "tool_calls": [call]}])
        self.assertEqual(evidence["outputs"], [{"tool": "other", "arguments": arguments}])
        self.assertEqual(evidence["tool_outputs"], [{"tool": "other"}])

    def test_non_dict_result_preserves_outer_value_and_still_collects_child_error(self):
        child = {"tool": "child", "status": "error", "error": "failed", "result": ["raw"]}
        evidence = EvidenceCollector().collect([{
            "tool": "outer", "status": "error", "result": "raw", "tool_calls": [child],
        }])
        self.assertEqual(evidence["outputs"], [{"tool": "outer", "result": "raw"}])
        self.assertEqual(evidence["tool_outputs"], [
            {"tool": "child", "status": "error", "error": "failed"},
        ])
        self.assertEqual(evidence["tool_errors"], [
            {"tool": "child", "error": "failed", "error_type": None},
        ])
