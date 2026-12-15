"""Deterministic fixtures for the offline database QA scorer."""
import csv
import io
import json
import unittest

from evals.dbqa_metrics import parse_answer, summarize, write_audit


def attempt(instance, condition, prediction, *, repeat=0, status="ok", seconds=1.0, category="first"):
    return {
        "instance_id": instance, "repeat": repeat, "condition": condition,
        "category": category, "status": status, "prediction": prediction,
        "key": "A", "seconds": seconds, "tools": [],
    }


class MetricsTests(unittest.TestCase):
    def test_public_audit_excludes_answers_and_private_payloads(self):
        row = dict(attempt(1, "agent", "A"), split="pilot", prompt="private", tools=[
            {"tool": "web_fetch", "status": "error", "error": "private"},
            {"tool": "database_lookup", "status": "ok", "retrieval_status": "matched", "query": "private"},
        ])
        result = io.StringIO()
        write_audit([row, dict(row, status="error", repeat=1)], result)
        self.assertNotIn("private", result.getvalue())
        first, failed = csv.DictReader(result.getvalue().splitlines())
        self.assertFalse({"key", "prediction", "prompt", "query"}.intersection(first))
        self.assertEqual((first["calls"], first["errors"], first["matched_database_calls"]), ("2", "1", "1"))
        self.assertEqual((first["correct"], failed["valid"], failed["correct"]), ("1", "0", "0"))

    def test_only_exact_tagged_choices_are_valid(self):
        for letter in "ABCDE":
            self.assertEqual(parse_answer(f" \n[ANSWER]{letter}[/ANSWER]\t"), letter)
        for text in (
            "", "A", "[ANSWER]a[/ANSWER]", "[ANSWER]F[/ANSWER]", "[ANSWER] A [/ANSWER]",
            "[ANSWER]AB[/ANSWER]", "[ANSWER]A[/ANSWER]\nExplanation",
            "[ANSWER]A[/ANSWER][ANSWER]B[/ANSWER]", "Result [ANSWER]A[/ANSWER]",
        ):
            self.assertIsNone(parse_answer(text), text)

    def test_errors_invalid_answers_and_unpaired_attempts_stay_in_denominators(self):
        result = summarize([
            attempt(1, "base", "B", seconds=4.0),
            attempt(1, "agent", "A"),
            attempt(2, "base", "A", seconds=2.0, category="second"),
            attempt(2, "agent", "A", status="error", seconds=5.0, category="second"),
            attempt(3, "base", None, seconds=10.0, category="second"),
            attempt(3, "agent", "B", seconds=6.0, category="second"),
            attempt(4, "agent", "A", seconds=2.0),
        ])
        base = result["conditions"]["base"]
        self.assertEqual(base["accuracy"], 1 / 3)
        self.assertEqual(base["median_seconds"], 4.0)
        self.assertEqual(base["by_category"]["second"], {
            "attempts": 2, "valid": 1, "correct": 1, "accuracy": 0.5, "median_seconds": 6.0,
        })
        agent = result["conditions"]["agent"]
        self.assertEqual((agent["attempts"], agent["valid"], agent["correct"]), (4, 3, 2))
        self.assertEqual(agent["accuracy"], 0.5)
        self.assertEqual(agent["median_seconds"], 3.5)
        paired = result["paired"]
        self.assertEqual(paired["pairs"], 3)
        self.assertEqual(paired["unpaired_attempts"], 1)
        self.assertEqual((paired["wins"], paired["losses"], paired["ties"]), (1, 1, 1))
        self.assertEqual(paired["accuracy_delta"], 0.0)
        json.dumps(result, allow_nan=False)

    def test_only_matching_repeats_form_pairs(self):
        result = summarize([
            attempt(1, "base", "A", repeat=1),
            attempt(1, "agent", "A", repeat=2),
        ])
        paired = result["paired"]
        self.assertEqual(paired["pairs"], 0)
        self.assertEqual(paired["unpaired_attempts"], 2)
        self.assertIsNone(paired["accuracy_delta"])
        self.assertIsNone(paired["bootstrap_95_ci"])
        empty = summarize([])
        self.assertEqual(set(empty["conditions"]), {"base", "agent"})
        for condition in empty["conditions"].values():
            self.assertEqual(condition["attempts"], 0)
            self.assertIsNone(condition["accuracy"])
            self.assertIsNone(condition["median_seconds"])
        json.dumps(empty, allow_nan=False)

    def test_archived_runs_retain_their_label_and_cannot_mix_with_agent(self):
        rows = [attempt(1, "base", "B"), attempt(1, "database_qa", "A")]
        report = summarize(rows)
        self.assertEqual(set(report["conditions"]), {"base", "database_qa"})
        self.assertEqual(report["paired"]["accuracy_delta"], 1.0)
        with self.assertRaisesRegex(ValueError, "Cannot mix"):
            summarize(rows + [attempt(2, "base", "A"), attempt(2, "agent", "B")])

    def test_cluster_bootstrap_keeps_opposite_repeats_together(self):
        rows = []
        for instance in range(4):
            rows.extend([
                attempt(instance, "base", "A"), attempt(instance, "agent", "B"),
                attempt(instance, "base", "B", repeat=1),
                attempt(instance, "agent", "A", repeat=1),
            ])
        paired = summarize(rows)["paired"]
        self.assertEqual((paired["pairs"], paired["instance_count"]), (8, 4))
        self.assertEqual(paired["bootstrap_95_ci"], [0.0, 0.0])

    def test_unequal_cluster_sizes_use_paired_attempt_denominator(self):
        rows = [
            attempt(1, "base", "B"), attempt(1, "agent", "A"),
            attempt(1, "base", "B", repeat=1), attempt(1, "agent", "A", repeat=1),
            attempt(2, "base", "A"), attempt(2, "agent", "B"),
        ]
        result = summarize(rows)
        self.assertEqual(result["paired"]["accuracy_delta"], 1 / 3)
        self.assertEqual(result["paired"]["bootstrap_95_ci"], [-1.0, 1.0])
        self.assertEqual(result, summarize(rows[::-1]))

    def test_invalid_identity_and_duplicate_rows_are_rejected(self):
        row = attempt(1, "base", "A")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize([row, row])
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            summarize([row, {**row, "condition": "agent", "key": "B"}])
        with self.assertRaisesRegex(ValueError, "Unknown condition"):
            summarize([{**row, "condition": "typo"}])


if __name__ == "__main__":
    unittest.main()
