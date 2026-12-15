"""Check saved BioAgent and MSCAN observations offline with the Python standard library."""

import csv
import hashlib
import json
import re
import struct
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "evidence"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(stem):
    return json.loads((DATA / f"{stem}.json").read_text(encoding="utf-8"))


def load_csv(stem):
    with (DATA / f"{stem}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_files(summary):
    files = load_csv("file_checks")
    receipts = load_csv("receipts")
    ids = {r["receipt_id"]: r for r in receipts}
    require(
        len(ids) == len(receipts) == summary["total_receipts"], "Receipt count mismatch"
    )
    require(
        len(files) == summary["attachments"] == summary["sha256_equal"],
        "File count mismatch",
    )
    require(
        len({r["return_transfer_id"] for r in files}) == len(files),
        "Reused return transfer ID",
    )
    require(
        sum(int(r["bytes"]) for r in files) == summary["bytes"], "Byte total mismatch"
    )
    require(
        Counter(f["kind"] for f in files) == summary["attachment_classes"],
        "File categories changed",
    )
    expected = {rid: int(r["files"]) for rid, r in ids.items()}
    require(
        Counter(f["receipt_id"] for f in files) == expected,
        "Files missing from a receipt",
    )
    restart = load_csv("after_restart_files")
    persisted = {(f["receipt_id"], f["file"]): f for f in restart}
    require(
        len(persisted) == len(restart) == len(files), "Persistence check incomplete"
    )
    for f in files:
        key = (f["receipt_id"], f["filename"])
        rec = ids[key[0]]
        require(
            f["sample"] == rec["sample"] and f["test"] == rec["test"],
            f"Wrong target {key}",
        )
        require(
            rec["same_target"]
            == rec["reloaded"]
            == rec["returned_to_new_session"]
            == "True",
            key,
        )
        digests = {
            f["sha256_" + stage] for stage in ("agent", "receipt", "browser", "return")
        }
        digest = persisted[key]["sha256_verified"]
        require(
            re.fullmatch(r"[a-f0-9]{64}", digest) and digests == {digest},
            f"Digest mismatch {key}",
        )
        require(f["all_equal"] == "True" and persisted[key]["bytes"] == f["bytes"], key)
    first = sum(f["return_attempts"] == "1" for f in files)
    require(
        first == summary["returns_succeeded_on_first_attempt"],
        "First-attempt count changed",
    )
    retries = [f["return_transfer_id"] for f in files if f["return_attempts"] != "1"]
    issue = load_json("transfer_exceptions")["return_retry"]
    require(
        retries == [issue["transfer_id"]] and issue["final"] == "succeeded",
        "Retry mismatch",
    )
    states = load_json("sample_snapshots")
    require(
        states["comparison_end"] == states["just_restored"],
        "Backend swap changed a sample",
    )
    require(len(states["final"]) == summary["samples"], "Unexpected sample count")
    observed = Counter(rec["sample"] for rec in receipts)
    for name, details in states["final"].items():
        require(
            details["receipt_count"] == observed[name],
            f"Receipt count changed for {name}",
        )
    after = load_json("after_restart")
    require(
        all(after["services_restarted"].values()) and after["same_identity"],
        "Restart incomplete",
    )
    require(
        after["files_matched"] == len(files) and after["sample_states_persisted"],
        "Persistence mismatch",
    )
    return ids


def check_jobs(summary, receipts):
    jobs = load_json("jobs")
    require(
        len({j["job_id"] for j in jobs}) == len(jobs) == summary["total_jobs"],
        "Job IDs changed",
    )
    require(len({j["run_id"] for j in jobs}) == len(jobs), "Run IDs are not unique")
    for job in jobs:
        rec = receipts[job["receipt_id"]]
        require(
            job["status"] == "succeeded" and job["destination"] == rec["sample"],
            job["test"],
        )
        require(
            job["output_count"] + job["added_test_files"] == int(rec["files"]),
            job["test"],
        )
    runs = load_csv("pipeline_matrix")
    require(len(runs) == summary["coverage"]["manifests"], "Manifest count changed")
    passed = {r["manifest"] for r in runs if r["manual"] == r["automatic"] == "passed"}
    for phase in ("original", "restored"):
        require(passed == {j["pipeline"] for j in jobs if j["phase"] == phase}, phase)
    auto = load_json("automatic_delivery")
    require(
        len(auto) == summary["automatic_deliveries"], "Automatic delivery count changed"
    )
    for proof in auto:
        require(receipts[proof["receipt"]]["route"] == "automatic", proof["receipt"])
        require(
            proof["manifest_matches"]
            and proof["target_matches"]
            and proof["hashes_match"],
            proof["sample"],
        )
        page = proof.get("page_observations")
        if page:
            require(
                page["control_unchanged"] and page["visible_without_reload"],
                proof["sample"],
            )
    remote = load_json("cromwell")
    require(
        {r["job_id"] for r in remote}
        == {j["job_id"] for j in jobs if j["execution"] == "Cromwell"},
        "Remote job IDs",
    )
    for r in remote:
        require(
            r["status"] == "Succeeded" and r["calls"] and r["outputs"],
            "Cromwell result missing",
        )
        for call in r["calls"]:
            require(
                call["cache_mode"] == "CallCachingOff" and call["exit"] == 0,
                "Cromwell execution",
            )
        for output in r["outputs"]:
            require(
                output["workflow_id_and_suffix_match"] and output["matches_length"],
                output["file"],
            )


def check_viewer():
    jars = load_json("backend_comparison")["jars"]
    require(
        jars["original_sha256"] == load_json("backend_comparison")["restored_sha256"],
        "JAR mismatch",
    )
    catalog = load_csv("resource_catalog")
    require(len(catalog) == 12, "Catalog queries missing")
    for row in catalog:
        require(row["http"] == "200", row["sample"])
        expected = "200" if row["phase"] == "comparison" else "500"
        require(row["application_code"] == expected, row["sample"])
    cards = load_json("result_cards")
    for phase in ("comparison", "restored"):
        for item in cards[phase]:
            require(
                item["initial"]["verified"] and item["reload"]["verified"], item["case"]
            )
    viewer = load_json("multiqc_viewer")
    for phase in ("comparison", "restored"):
        data = viewer[phase]
        require(data["sha256_mscan"] == viewer["sha256"], "MultiQC bytes changed")
        require(
            data["rows_sorted_both_ways"] and data["hidden"] and data["restored"],
            "MultiQC controls",
        )
    export = load_json("viewer_export")
    require(
        sha256(DATA / "viewer_table.csv") == export["sha256"], "Viewer export changed"
    )
    values = {
        r["Sample"]: [int(r[k]) for k in ("Input", "Stage A", "Stage B")]
        for r in load_csv("viewer_table")
    }
    require(
        values == export["rows"] and values["Total"] == viewer["totals"],
        "Viewer values changed",
    )
    charts = load_json("extra_charts")
    require(
        sorted(charts["scatter_xy"]) == sorted([v[0], v[2]] for v in values.values()),
        "Scatter plot",
    )
    require(
        [sorted(v) for v in charts["violin_columns"]]
        == [sorted(v) for v in zip(*values.values())],
        "Violin plot",
    )


def check_package(summary):
    shots = load_json("screenshots")
    paths = {shot["path"] for shot in shots}
    actual = {
        p.relative_to(BASE).as_posix() for p in (BASE / "screenshots").rglob("*.png")
    }
    require(
        len(paths) == len(shots) == summary["screenshots"] and paths == actual,
        "Screenshot index mismatch",
    )
    for shot in shots:
        path = BASE / shot["path"]
        require(sha256(path) == shot["sha256"], f"Screenshot changed {path.name}")
        with path.open("rb") as src:
            head = src.read(24)
        require(head[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG {path.name}")
        require(
            struct.unpack(">II", head[16:24]) == (shot["width"], shot["height"]),
            path.name,
        )
    for line in (BASE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = (BASE / name).resolve()
        require(
            BASE in path.parents and sha256(path) == digest,
            f"Package file changed {name}",
        )


def main():
    summary = load_json("summary")
    receipts = check_files(summary)
    check_jobs(summary, receipts)
    check_viewer()
    check_package(summary)
    print(
        f"Verified {summary['total_jobs']} jobs, {len(receipts)} receipts, "
        f"{summary['attachments']} file comparisons and {summary['screenshots']} screenshots."
    )
    print(
        "Verified the saved failures, viewer values, restart observations and package hashes offline."
    )


if __name__ == "__main__":
    main()
