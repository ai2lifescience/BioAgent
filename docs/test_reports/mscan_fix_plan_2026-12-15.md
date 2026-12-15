# BioAgent and MSCAN integration fix plan

**Proposed on 15 December 2026. No fixes have been applied.**

**Fix the MSCAN database schema first.** The original backend delivered all 26 job outputs to the intended samples. It failed to save a valid synthetic quality control (QC) file on both attempts and failed to list results for all four test samples. These failures do not require a new BioAgent tool.

The [end-to-end report](mscan_end_to_end_2026-12-15.md) documents the fresh test project `Bridge_53cd97e5`. Four of 28 pipeline manifests were exercised across nine demo jobs. The remaining 24 were skipped. The viewer tests used synthetic counts. Full biological workflow compatibility and production single sign-on remain unverified.

## 1. Align the database with the MSCAN release

| Table | Missing fields | Evidence |
|---|---|---|
| `sample_info` | `run_seconds`, `kmer_run_seconds` | The import error named `run_seconds`. The schema inspection found both gaps. |
| `func_reads_result` | `run_seconds` | The catalog error named this column. |
| `func_assembly_result` | `run_seconds` | The schema inspection found the gap. Its effect on this test was not established. |

A temporary backend build omitted these four mappings. The failed import and search then succeeded using the original transfer IDs. Restoring the original JAR reproduced both failures. The temporary build was removed. Keep the Java mappings because other SQL queries still reference the fields.

A later read-only inspection also found `run_seconds` missing from `commec_screen_result`, `mash_summary`, `molecular_typing_result` and `screenmec_result`. Review these separately against the intended release. The end-to-end test did not establish that they caused either failure.

### Recommended migration sequence

1. Compare the release schema, entity mappings and SQL queries. Check for an existing migration that the deployment missed.
2. If needed, prepare a versioned migration for the confirmed gaps. Verify the column types against the release and allow unknown historical durations to remain `NULL`. Preserve existing records.
3. Test on a disposable database copy, including an upgrade from the deployed schema. Verify the backup and recovery plan before rollout.
4. Add a read-only compatibility check at startup. Consider Flyway for tracking applied migrations and preventing future version drift.

See the [schema and JAR comparison](mscan_end_to_end_2026-12-15/evidence/backend_comparison.json) and [catalog results by phase](mscan_end_to_end_2026-12-15/evidence/resource_catalog.csv).

## 2. Keep responsibilities clear

| Component | Recommended change |
|---|---|
| BioAgent | Report job completion, file delivery and native import separately. Confirm native fields before describing QC results. Treat absent counts as unavailable. |
| Web Bridge | Track the run, transfer and receipt IDs separately. Keep attempt history and use bounded retries with the same transfer ID for transient transport failures. |
| MSCAN backend | Own migrations, input validation and result storage. Validate before creating a sample, preserve existing values on failure and return a short error with a diagnostic ID. |
| MSCAN frontend | Check the application status even when HTTP returns 200. Keep downloads accessible during catalog errors, hide raw SQL and distinguish same-named files by origin. |

For automatic delivery, the [live interoperability check](../../web_bridge/tests/check_mscan_interoperability.py#L67-L68) expects `run_id` on MSCAN receipts. The observed receipts omitted that field. Resolve the BioAgent run to its delivery ID, then match that ID to the MSCAN receipt’s `id` and verify the destination sample. A search command ID cannot establish delivery.

## 3. Retest before release

Use a fresh project and the intended release build. The file totals below include 30 job outputs, five synthetic display files and five destination markers across both builds. The 26-output row covers only the original backend.

| Check | Observed | Target for the next test |
|---|---|---|
| Explicit and automatic delivery on the original backend | 13/13 files per route | All files reach the correct sample on both routes |
| Return to separate BioAgent sessions | 39/40 on the first attempt, 40/40 after one retry | All succeed on the first attempt in the normal test. Verify retry recovery separately. |
| Native synthetic QC import | 0/2 valid attempts on the original backend, 4/4 synthetic samples on the temporary build | Every valid import persists once and displays the expected counts |
| Result discovery | 0/4 samples on the original backend, 4/4 on the temporary build | All four samples list every expected filename without SQL errors |
| Invalid submissions | Three empty sample records remained | No new placeholders or receipts. Existing results stay intact. |
| Integrity and persistence | 40/40 files matched before and after restart | All SHA-256 values still match after restart and fresh login |
| Visualization | Saved cards, MultiQC controls and CSV export worked after restoration | A newly imported report opens, sorts and exports correctly on the release build |

**Release decision.** Keep native result import on hold until the intended release can both save and discover new results. Reading a report saved by the temporary build only verifies the read path.

[File checks](mscan_end_to_end_2026-12-15/evidence/file_checks.csv) · [Transfer failures and retries](mscan_end_to_end_2026-12-15/evidence/transfer_exceptions.json) · [Restart checks](mscan_end_to_end_2026-12-15/evidence/after_restart.json)
