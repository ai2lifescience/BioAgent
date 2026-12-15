# BioAgent and MSCAN end-to-end test

**15 December 2026 · 11:54–12:30 Asia/Shanghai · Fresh project `Bridge_53cd97e5`**

[Open the interactive report](mscan_end_to_end_2026-12-15/index.html) · [Read the illustrated PDF](mscan_end_to_end_2026-12-15/report.pdf) · [Check the file hashes](mscan_end_to_end_2026-12-15/evidence/file_checks.csv) · [See all 28 pipeline decisions](mscan_end_to_end_2026-12-15/evidence/pipeline_matrix.csv)

**File delivery worked. Native result import failed on the original MSCAN backend.** A user could run an example in BioAgent, find its files under the correct sample in MSCAN and pull them back. The original backend rejected both submissions of a valid synthetic count file and returned a database error during result discovery. I would hold release of the native results feature until those failures are fixed and retested.

To inspect this run in MSCAN, open **Analysis Results → Metagenomic** with the same development identity and filter **Find sample** by `53cd97e5`. Choose `Live_auto_53cd97e5` for a remote job or `QC_report_53cd97e5` for the interactive viewer. The latter was populated during the temporary backend comparison.

## What the test established

| User action | Observed result |
|---|---|
| Run an example in standalone BioAgent and explicitly send outputs | **4/4 jobs** completed and **13/13 files** reached the intended sample on the original backend. |
| Start a job inside MSCAN and let the system deliver it | **4/4 jobs** on the original backend delivered **13/13 files**. The comparison build also received a fifth job with four outputs and one added display file. |
| Bring files back into separate BioAgent sessions | **39/40** succeeded on the first attempt. Retrying one interrupted download brought the final count to **40/40**. |
| Search for the new results | The original catalog failed on **4/4** samples, succeeded on **4/4** with the comparison build, then failed again on **4/4** after restoration. |
| Populate native QC cards | The original backend accepted **0/2** valid attempts. The comparison build populated **4/4** synthetic samples, including one delivered automatically. |
| View results already saved in MSCAN | Cards, the embedded assistant, MultiQC interactions and CSV export worked after restoring the original backend. The catalog error still appeared on the sample page. |
| Restart and sign in again | All **9 jobs**, **15 samples**, **17 receipts** and **40 files** remained accessible. All file bytes matched again. |

The 40 files comprise **30 pipeline outputs, five synthetic display files and five small destination markers**. The total is 2,160,259 bytes. The original backend received 26 pipeline outputs and four markers. The temporary build received four outputs, five display files and one marker. Duplicate filenames across receipts were counted separately by file ID. The [receipt ledger](mscan_end_to_end_2026-12-15/evidence/receipts.csv) and [four-way file comparison](mscan_end_to_end_2026-12-15/evidence/file_checks.csv) preserve this distinction.

## What a user sees

### 1. An automatic remote job on the original backend

I launched the WDL example in the [MSCAN assistant](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-wdl-launch.png), approved the bundled inputs, then closed the browser while the job was running. The job finished on Cromwell. Reopening the same conversation in BioAgent showed the workflow outputs. MSCAN acknowledged one delivery on its first attempt.

![BioAgent shows the completed remote job with three outputs](mscan_end_to_end_2026-12-15/screenshots/agent/stock-automatic-wdl-answer.png)

**MSCAN received the files even though the page looks broken.** The menu contains `report.md`, `metrics.json`, `normalized.fasta` and the pre-existing test marker `destination.txt`. The marker was created in this test to select the destination before launching the job. The raw SQL message pushes the toolbar out of position.

![Original MSCAN backend shows the intended sample, three job files, a marker and a catalog error](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-wdl-received.png)

### 2. Two ways to deliver the four examples

Each pair links to original browser captures. Clicking the BioAgent link shows the agent result. The MSCAN link shows the actual download menu on the original backend. The four templates have no registered native importer. Their standard outputs appear as attachments.

| Example | Explicit transfer | Automatic delivery | While the automatic job ran |
|---|---|---|---|
| Shell | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/shell-receipt.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/shell-mscan.png) | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/stock-automatic-shell-answer.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-shell-no-reload.png) | Closed the assistant drawer. Four files appeared without refreshing. |
| Snakemake | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/snakemake-receipt.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/snakemake-mscan.png) | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/stock-automatic-snakemake-answer.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-snakemake-no-reload.png) | Left the page open. Its normal polling picked up three files. |
| Nextflow | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/nextflow-receipt.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/nextflow-mscan.png) | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/stock-automatic-nextflow-answer.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-nextflow-no-reload.png) | Switched to [another test sample](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-nextflow-control.png) while running. The delivery stayed on the launch sample. |
| WDL | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/wdl-receipt.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/wdl-mscan.png) | [BioAgent](mscan_end_to_end_2026-12-15/screenshots/agent/stock-automatic-wdl-answer.png) · [MSCAN](mscan_end_to_end_2026-12-15/screenshots/mscan/stock-automatic-wdl-received.png) | Closed the browser. Delivery completed before reopening the page. |

Cromwell independently reported both WDL workflows as succeeded, with `CallCachingOff`, a running execution event and exit code 0. The six object keys matched the respective workflow IDs and output path suffixes. BioAgent rejected the explicit WDL native sync because the demo has no importer. The agent then pushed the three files as attachments. This is expected for this demo and leaves registered native workflow sync unverified. See the [job and example hashes](mscan_end_to_end_2026-12-15/evidence/jobs.json), [Cromwell checks](mscan_end_to_end_2026-12-15/evidence/cromwell.json) and [automatic delivery records](mscan_end_to_end_2026-12-15/evidence/automatic_delivery.json).

### 3. A new job feeding the native viewer during the comparison

For a ninth execution I ran the Shell demo inside MSCAN. The agent produced its four normal files and separately counted nested groups of the three demo labels. It added a synthetic display file with the values **3, 2 and 1**. The browser closed before the job finished. MSCAN received all five files on `Roundtrip_53cd97e5` and displayed **66.667%** and **33.333%** of the first count.

[BioAgent job and extra file](mscan_end_to_end_2026-12-15/screenshots/agent/cmp-automatic-shell-answer.png) · [MSCAN receipt and download menu](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-automatic-shell-received.png) · [Unobstructed cards](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-automatic-shell-cards.png)

I also took [four files back into a different agent session](mscan_end_to_end_2026-12-15/screenshots/agent/return_shell-agent.png) from the first Shell run. That session [derived the same three display values](mscan_end_to_end_2026-12-15/screenshots/agent/return_shell-flow-agent.png) and sent them to `Flow_demo_53cd97e5`. The embedded assistant then [exported those rows to CSV](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-embed-flow.png). A separate [direct file import](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-embed-shell.png) reproduced the 64-byte demo table exactly.

These are interface checks using simulated counts. No biological QC measurement or scientific accuracy claim follows from them.

### 4. Interactive results in MSCAN

I rendered a fresh MultiQC 1.35 report from four artificial batches, then had BioAgent [send the HTML and count file together](mscan_end_to_end_2026-12-15/screenshots/agent/counts-receipt.png). The temporary backend saved the native record. The original backend subsequently served the same 2,151,390-byte HTML. The embedded assistant read the selected table and figure without being given the expected numbers.

![MSCAN and its embedded BioAgent assistant agree on three synthetic counts during the comparison](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-embed-qc.png)

The cards displayed **12,500**, **10,875** and **9,500**, with shares **87.000%** and **76.000%**. An unavailable fourth metric stayed as a dash. I checked the text, rendered bar widths and reload behavior. Across seven page observations, including six sample changes, the selected sample, URL, values and report button stayed consistent. Every observation on the original backend still showed the catalog error. [Restored backend with assistant](mscan_end_to_end_2026-12-15/screenshots/mscan/restored-embed-counts.png) · [Card measurements](mscan_end_to_end_2026-12-15/evidence/result_cards.json)

![MultiQC opened from MSCAN with four synthetic batches, the sorted table and a hover tooltip](mscan_end_to_end_2026-12-15/screenshots/mscan/restored-multi-chart.png)

- Sorting the input column reversed the row order. [Hiding Stage B](mscan_end_to_end_2026-12-15/screenshots/mscan/restored-multi-toggle.png) reduced the chart from 12 bars to eight. Restoring it brought back all 12.
- The [scatter plot](mscan_end_to_end_2026-12-15/screenshots/mscan/after-scatter-full.png) and [violin plot](mscan_end_to_end_2026-12-15/screenshots/mscan/after-violin.png) matched the CSV values. The table includes a **Total** row, so both views treat the four batches and their sum as five points per column. The scatter dialog retained a small loading label even after the points and tooltip worked.
- After a fresh login, **Export as CSV** opened the Images tab in this viewer. Selecting **Data → Comma-separated → Download Plot Data** produced [the checked CSV](mscan_end_to_end_2026-12-15/evidence/viewer_table.csv). [Export screen](mscan_end_to_end_2026-12-15/screenshots/mscan/restart-export.png) · [Chart verification](mscan_end_to_end_2026-12-15/evidence/extra_charts.json) · [MultiQC checks](mscan_end_to_end_2026-12-15/evidence/multiqc_viewer.json)

## Why native import and search failed

The original Java mappings expected four timing columns absent from the configured database. A read-only comparison covered 12 mapped tables. The errors directly named `sample_info.run_seconds` on count import and `func_reads_result.run_seconds` during discovery. The other two mismatches are additional schema gaps.

| Table | Missing fields | Evidence |
|---|---|---|
| `sample_info` | `run_seconds`, `kmer_run_seconds` | Native count import failed during the sample lookup. |
| `func_reads_result` | `run_seconds` | The catalog returned HTTP 200 with application code 500. |
| `func_assembly_result` | `run_seconds` | Detected by the schema check only. |

I kept the configured database and the same new samples. A temporary local JAR excluded only those four mappings in three entity classes. No schema change was applied. Both [the failed count transfer](mscan_end_to_end_2026-12-15/screenshots/diagnostics/qc-agent.png) and [the failed search](mscan_end_to_end_2026-12-15/screenshots/diagnostics/discovery-agent.png) succeeded on their original IDs with that build. Restoring the original JAR reproduced [the valid-file failure](mscan_end_to_end_2026-12-15/screenshots/diagnostics/qc-recheck-agent.png) and the catalog failures. The restored binary matched its starting SHA-256. The temporary build was removed.

| Check | Original | Temporary comparison | Original restored |
|---|---|---|---|
| Catalog on the four original samples | 0/4 complete | 4/4 complete, all 13 filenames | 0/4 complete |
| Same valid count file on `Counts_demo` | Failed, no receipt | Same ID succeeded once | New ID failed, prior values retained |
| Ordinary downloads | Worked despite the error | Worked with a clean toolbar | Worked after restart |
| Saved cards and MultiQC | No saved test report yet | Created and verified | Read, interacted and exported |

[Schema and binary checks](mscan_end_to_end_2026-12-15/evidence/backend_comparison.json) · [Catalog results](mscan_end_to_end_2026-12-15/evidence/resource_catalog.csv) · [Sample snapshots](mscan_end_to_end_2026-12-15/evidence/sample_snapshots.json) · [Comparison toolbar](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-shell-mscan.png)

## Other findings and recommended fixes

| Priority | Observed behavior | Recommended acceptance check |
|---|---|---|
| Release blocker | The backend and schema disagree. A completed agent turn can still contain a failed transfer. | Align the deployment schema and Java mappings through a reviewed migration. Check compatibility at startup. Rerun the valid-file and catalog checks against the intended release build. Require a persisted receipt and native fields before reporting native success. |
| High | MSCAN exposes SQL and mapper details in the toolbar. The page can scroll horizontally to reach the download button. | Return a short user-safe error with a diagnostic ID. Keep working downloads visible when native lookup fails. Check both HTTP and the application code. |
| High | The [search answer](mscan_end_to_end_2026-12-15/screenshots/diagnostics/discovery-retry-agent.png) called a search command ID a receipt and described demo text normalization as native QC. The [selected sample had no native values](mscan_end_to_end_2026-12-15/screenshots/mscan/cmp-truth-embed-shell.png). | Distinguish job, command and receipt IDs. Base native status on the persisted receipt and native fields. Missing fields should be reported as unavailable. |
| High | The repository’s [live check](../../web_bridge/tests/check_mscan_interoperability.py#L67-L68) indexes `run_id` on received records. That field was absent in the observed automatic receipts. | Correlate the agent run to its delivery ID, then match MSCAN `id` and target. All five automatic deliveries matched this way. |
| Medium | One return of `report.md` stopped before HTTP response headers arrived. [Retrying the same command](mscan_end_to_end_2026-12-15/screenshots/agent/return_stock-automatic-snakemake-retry-agent.png) restored 590 bytes. | Retain attempt history and offer a bounded same-ID retry for transient transport failures. The exact network cause remains unknown. |
| Medium | Malformed, blank and increasing-count fixtures were rejected but left three empty samples. A [blank replacement](mscan_end_to_end_2026-12-15/screenshots/diagnostics/empty-existing-agent.png) preserved the prior valid values. | Validate before creating a destination or roll back the newly created placeholder. Verify that invalid submissions create neither records nor empty samples. |
| Medium | Two entries named `qc_counts.tsv` appeared for one native sample because the attachment and native resource had distinct IDs. Retrying a completed command was [correctly rejected](mscan_end_to_end_2026-12-15/screenshots/diagnostics/qc-retry-agent.png). | Label origin and receipt when filenames repeat. Keep the completed-command guard. |
| Low | A zero-byte upload was rejected with HTTP 400 and a misleading message that it exceeded 5 GiB. No file was created. | Give empty uploads a distinct error in [the upload validator](../../interfaces/uploads.py#L114-L117). |

## Scope and evidence

- **Fresh data only.** BioAgent used separate test sessions and tracking databases. I verified bundled input hashes before approval. The sample picker was filtered to the new project. Only its samples were selected for testing. Account details were masked in the browser captures. No earlier user result was used as test evidence.
- **Coverage.** Four software demonstrations ran twice against the original backend, once per delivery method. One extra Shell run used the comparison build. The [pipeline inventory](mscan_end_to_end_2026-12-15/evidence/pipeline_matrix.csv) marks the other 24 manifests as skipped for safety and scope, including the sequence-analysis template. None count as passes. The connector advertised 23 direct and 15 file-import registrations. Registration alone does not establish that a workflow runs or imports correctly. Full biological metagenomics remains unverified.
- **Environment.** GPT-5.6 Sol (Premium), Chrome, real BioAgent and MSCAN services, local Docker executions and remote Cromwell with object storage. Login used development OAuth bypass. Both apps resolved to the same account. Production CAS, cross-account isolation and large scientific datasets were outside this test. [Versions and run totals](mscan_end_to_end_2026-12-15/evidence/summary.json)
- **Retention.** The original application source, deployed JAR and shared schema were left unchanged. The four locally started services were stopped. The new project contains 15 test samples, including three empty placeholders. The test files and receipts were retained. [After restart](mscan_end_to_end_2026-12-15/evidence/after_restart.json) · [Rechecked file hashes](mscan_end_to_end_2026-12-15/evidence/after_restart_files.csv)
- **Offline review.** The [interactive gallery](mscan_end_to_end_2026-12-15/index.html) contains 48 full-resolution captures. Run `python docs/test_reports/mscan_end_to_end_2026-12-15/verify.py` from the repository root to validate the packaged evidence without credentials or service access. The verifier checks saved observations only. [Transfer exceptions](mscan_end_to_end_2026-12-15/evidence/transfer_exceptions.json) · [Embedded assistant checks](mscan_end_to_end_2026-12-15/evidence/embedded_checks.json) · [Screenshot index](mscan_end_to_end_2026-12-15/evidence/screenshots.json)
