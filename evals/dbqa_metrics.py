"""Offline scoring for two conditions evaluated on repeated questions."""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import random
import re
from statistics import median, quantiles
from typing import TextIO


_LETTERS = tuple("ABCDE")


def parse_answer(text: str) -> str | None:
    """Accept exactly one tagged uppercase choice, ignoring outer whitespace."""
    match = re.fullmatch(r"\[ANSWER\]([A-E])\[/ANSWER\]", text.strip())
    return match[1] if match else None


def _outcome(row: dict) -> tuple[bool, bool]:
    valid = row["status"] == "ok" and row["prediction"] in _LETTERS
    return valid, valid and row["prediction"] == row["key"]


def _counts(attempts: list[tuple[bool, bool, float]]) -> dict:
    correct = sum(hit for _, hit, _ in attempts)
    return {
        "attempts": len(attempts),
        "valid": sum(valid for valid, _, _ in attempts),
        "correct": correct,
        "accuracy": correct / len(attempts) if attempts else None,
        "median_seconds": median(seconds for _, _, seconds in attempts) if attempts else None,
    }


def _bootstrap_ci(clusters: dict[int, list[int]]) -> list[float] | None:
    """Percentile interval for the paired accuracy difference, clustered by question."""
    if not clusters:
        return None
    # Keep every matched repeat of a sampled question together. A partial pilot
    # can have different numbers of matched repeats per question.
    population = [(sum(clusters[i]), len(clusters[i])) for i in sorted(clusters)]
    rng = random.Random(0)
    draws = []
    for _ in range(2000):
        sample = rng.choices(population, k=len(population))
        changes, counts = zip(*sample)
        draws.append(sum(changes) / sum(counts))
    cuts = quantiles(draws, n=40, method="inclusive")
    return [cuts[0], cuts[-1]]


def summarize(rows: list[dict]) -> dict:
    """Compare agent or archived database_qa against base on matching ID/repeat pairs."""
    labels = {row["condition"] for row in rows}
    if {"agent", "database_qa"} <= labels:
        raise ValueError("Cannot mix agent and archived database_qa runs.")
    agent = "database_qa" if "database_qa" in labels else "agent"
    groups = {condition: defaultdict(list) for condition in ("base", agent)}
    outcomes = defaultdict(dict)
    questions = {}
    for row in rows:
        instance, repeat = row["instance_id"], row["repeat"]
        condition, category, key = row["condition"], row["category"], row["key"]
        if condition not in groups:
            raise ValueError(f"Unknown condition {condition!r}")
        pair = outcomes[instance, repeat]
        if condition in pair:
            raise ValueError(f"Duplicate attempt for {instance=}, {repeat=}, {condition=}")
        if key not in _LETTERS or questions.setdefault(instance, (category, key)) != (category, key):
            raise ValueError(f"Invalid or inconsistent category or key for instance {instance}")
        valid, hit = _outcome(row)
        groups[condition][category].append((valid, hit, row["seconds"]))
        pair[condition] = hit

    conditions = {}
    for condition, categories in groups.items():
        attempts = [attempt for category in categories.values() for attempt in category]
        conditions[condition] = {
            **_counts(attempts),
            "by_category": {name: _counts(categories[name]) for name in sorted(categories)},
        }

    clusters = defaultdict(list)
    for (instance, _), pair in outcomes.items():
        if len(pair) == 2:
            clusters[instance].append(pair[agent] - pair["base"])
    changes = [change for cluster in clusters.values() for change in cluster]
    paired = {
        "pairs": len(changes),
        "instance_count": len(clusters),
        "unpaired_attempts": len(rows) - 2 * len(changes),
        "wins": changes.count(1),
        "losses": changes.count(-1),
        "ties": changes.count(0),
        "accuracy_delta": sum(changes) / len(changes) if changes else None,
        "bootstrap_95_ci": _bootstrap_ci(clusters),
    }
    return {"conditions": conditions, "paired": paired}


def write_audit(rows: list[dict], destination: TextIO) -> None:
    """Export outcomes and resource use without answers, queries, URLs or tool bodies."""
    columns = ("instance_id", "category", "split", "repeat", "condition", "status")
    writer = csv.writer(destination, lineterminator="\n")
    writer.writerow((*columns, "valid", "correct", "seconds", "input_tokens", "output_tokens",
                     "calls", "errors", "matched_database_calls"))
    for row in sorted(rows, key=lambda r: (r["instance_id"], r["repeat"], r["condition"])):
        calls = row["tools"]
        valid, hit = _outcome(row)
        errors = sum(c.get("status") == "error" for c in calls)
        matches = sum(
            c.get("tool") == "database_lookup" and c.get("retrieval_status") == "matched"
            for c in calls
        )
        writer.writerow((
            *(row[k] for k in columns), int(valid), int(hit), row["seconds"],
            row.get("input_tokens", ""), row.get("output_tokens", ""), len(calls), errors, matches,
        ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, help="Local runs.jsonl from evals.dbqa_live")
    parser.add_argument("--csv", type=Path, help="Create an answer-free CSV at a new path")
    args = parser.parse_args()
    with args.runs.open(encoding="utf-8") as source:
        rows = [json.loads(line) for line in source if line.strip()]
    report = summarize(rows)
    if args.csv:
        with args.csv.open("x", encoding="utf-8", newline="") as destination:
            write_audit(rows, destination)
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
