# BioAgent & MSCAN End-to-End Pipeline and Interoperability Test Report

**25 December 2026 · 17:30–19:28 Asia/Shanghai · Git `d26702a` (`pipeline2agent-v4.0.0` / `main`) · Fresh MSCAN Project `Pipeline_E2E_20261225`**

[Pipeline Matrix CSV](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv) · [Summary JSON](pipeline_mscan_e2e_2026-12-25/evidence/summary.json) · [Full Run Results JSON](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json) · [Bidirectional Interop Logs](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json) · [UI Snapshot Index](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json)

---

## Executive Summary

All **29 non-template pipelines** registered in BioAgent (excluding the 5 internal `template_*` workflows) were exercised live against the deployed **CNCB OAuth (`:8090`)**, **BioAgent (`:8000`, `gpt-5.6-sol`)**, **Cromwell (`192.168.164.46:39000`)**, **VersityGW S3 (`192.168.164.46:7070`)**, **MSCAN Backend (`:8080`, `mscan-admin.jar`)**, and **MSCAN Frontend (`:8848`)** stack.

- **Pipeline Execution (BioAgent → Cromwell):** **25 / 29** workflows completed successfully on Cromwell (including **21 / 23** workflows with bundled `data/input/` examples and **4 / 6** newly added PR #65/#66 workflows without bundled `data/` directories). Of the remaining 4: **1** (`pathogen_variant_risk_assessment`) is intentionally disabled by BioAgent's runtime safety policy, **1** (`traceback_covid19`) remained `Running` in `run_msa2_mutlist` past 80 minutes, and **2** PR #65 workflows without bundled example data (`metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation`) failed on Cromwell due to unmatched/single-sample input data.
- **Data Interoperability (BioAgent ↔ MSCAN):**
  - **Direct Cromwell Native Sync (`website_result_sync`):** **14 / 21** attempted pipelines natively imported into MSCAN (`state: imported`). All **7 / 21** failures were caused by a single root cause: missing `run_seconds` / `kmer_run_seconds` columns in MSCAN's MySQL schema.
  - **File Delivery & Native File Import (`website_push`):** **23 / 25** attempted pushes succeeded (`file_delivery: delivered`), transferring **114 files** (**190,609,204 bytes / ~181.8 MB**) across **23 MSCAN samples** in project `Pipeline_E2E_20261225`. Both newly added functional-annotation workflows (`genomic_functional_annotation` / `FuncAssembly` and `metagenomic_functional_annotation` / `FuncReads`) achieved **`native_imports: imported`** via `website_push`. Only the **2 QC pipelines** failed `website_push` (again due to `sample_info.run_seconds`).
  - **MSCAN → BioAgent Return Path:** `website_search` failed (`0 / 2`) due to the same `run_seconds` schema mismatch, while direct `website_pull` (`result:<receipt_id>:<file_id>`) succeeded (`1 / 1`) with an exact byte-for-byte **SHA-256** match (`356 B`).
- **Webpage & Embedded Assistant Integration:** BioAgent standalone (`:8000`), MSCAN (`:8848`), and the **embedded BioAgent drawer inside MSCAN** work cleanly together with **0 browser console/page errors**. MSCAN natively renders tables and charts for **10** populated programs (`metax`, `bacdef`, `bacsec`, `bacbgc`, `risk`, `snp`, `detection` genomic, `phi` metagenome, `tcdb` genome & metagenome), faithfully reflects 0-hit demo outputs for **4** (`assembly`, `growth`, `strain_meta`, `phi` genome), and exposes **Download files** for all 23 pushed samples. However, the raw `Unknown column 'run_seconds'` SQL error banner overflows the top toolbar on every MSCAN sample page and breaks rendering of both `funcflow` result tabs.

### Scorecard

| Dimension | Outcome | Notes |
| --- | ---: | --- |
| Non-template pipelines in scope | **29** | Excludes 5 `template_*` workflows (`34` total registered) |
| Cromwell execution succeeded | **25 / 29** | 21/23 bundled-data + 4/6 new PR #65/#66 workflows |
| Cromwell failed (missing matched example data) | **2 / 29** | `metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation` |
| Cromwell timed out (still `Running` >80 min) | **1 / 29** | `traceback_covid19` (`run_msa2_mutlist` on 151 KB `query.fasta`) |
| Disabled by BioAgent safety policy | **1 / 29** | `pathogen_variant_risk_assessment` |
| MSCAN `website_result_sync` succeeded | **14 / 21** | All 7 failures caused by missing `run_seconds` / `kmer_run_seconds` columns |
| MSCAN `website_push` delivered | **23 / 25** | 114 files, 190.6 MB across 23 samples; 2 QC pushes blocked by `sample_info.run_seconds` |
| MSCAN native imports total | **16** | 14 via `website_result_sync` + 2 via `website_push` (`FuncAssembly`, `FuncReads`) |
| MSCAN → BioAgent `website_search` | **0 / 2** | Blocked by missing `run_seconds` column on `func_reads_result`/`func_assembly_result` |
| MSCAN → BioAgent `website_pull` (by ID) | **1 / 1** | Byte-for-byte SHA-256 verified (`fd508a55...`, 356 B) |
| BioAgent ↔ MSCAN embedded UI | **Pass** | Embedded assistant read live MSCAN sample & table data accurately; 0 JS errors |
| Browser snapshots captured | **25 PNGs** | 2 BioAgent + 23 MSCAN views under `pipeline_mscan_e2e_2026-12-25/screenshots/` |

---

## Test Environment

- **Services (all bound to `0.0.0.0`, real network):**
  - CNCB OAuth: `http://192.168.75.56:8090` (`OAUTH_AGENT_LOGIN_BYPASS=true`, MySQL `192.168.164.46:3306/cncb_oauth`)
  - BioAgent: `http://192.168.75.56:8000` (`AGENT_AUTH_MODE=oauth`, model `gpt-5.6-sol` via OpenRouter, `CROMWELL_URL=http://192.168.164.46:39000`, S3 `http://192.168.164.46:7070`)
  - MSCAN Backend: `http://192.168.75.56:8080/cncb/` (`mscan-admin.jar --spring.profiles.active=druid`)
  - MSCAN Frontend: `http://192.168.75.56:8848/` (Vite dev server)
- **Target MSCAN Project:** `Pipeline_E2E_20261225` (owner `bioagent-fixed` / `bioagent@local`), with distinct per-pipeline samples created via `create_missing=true` across `meta`, `genomic`, and `synthetic` data types.
- **No production source, JAR, or MySQL schema modifications were made.**

---

## Full 29-Pipeline Execution & MSCAN Interoperability Matrix

> **Legend:** `Sync` = `website_result_sync` (direct Cromwell native sync; `n/a` for the 6 PR #65/#66 pipelines not registered in MSCAN's `cromwell_result_sync` list). `Push` = `website_push` (file delivery + `ResultImporterRegistry` native file import; `superseded` means `result_sync` had already populated the native record and MSCAN preserved it while attaching files).

| # | Pipeline | Bundled Data | Type | Duration | Cromwell Status | MSCAN `result_sync` | MSCAN `push` (Files / Bytes) | Native Push State | MSCAN UI View & Snapshot |
| ---: | --- | :---: | --- | ---: | --- | --- | --- | --- | --- |
| 1 | `bacterial_biosynthetic_gene_clusters` | Yes | `genomic` | 283.2s | **Succeeded** | **Imported** (`bacbgc`) | **Delivered** (4 / 1.76 MB) | `superseded` | 255 Pfam/BGC rows · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png) |
| 2 | `bacterial_defense_system_annotation` | Yes | `genomic` | 223.6s | **Succeeded** | **Imported** (`bacdef`) | **Delivered** (4 / 25.6 KB) | `superseded` | 6 defense systems · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png) |
| 3 | `bacterial_secretion_system_annotation` | Yes | `genomic` | 356.9s | **Succeeded** | **Imported** (`bacsec`) | **Delivered** (3 / 40.9 KB) | `superseded` | 22 secretion systems · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png) |
| 4 | `bacterial_viral_variant_analysis` | Yes | `genomic` | 99.5s | **Succeeded** | **Imported** (`snp`) | **Delivered** (4 / 1.0 KB) | `unsupported` | 3 variant positions, 2 nonsyn, 1 stop · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png) |
| 5 | `genomic_pathogen_identification` | Yes | `genomic` | 105.1s | **Succeeded** | **Imported** (`detection`) | **Delivered** (8 / 28.5 MB) | `unsupported`* | Contig `NC_045512.2` (SARS-CoV-2); summary `—` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png) |
| 6 | `metagenomic_de_novo_assembly` | Yes | `meta` | 831.3s | **Succeeded** | **Imported** (`assembly`) | **Delivered** (4 / 19.4 KB) | `superseded` | 0 species / 0 classified contigs (matches 0 B reports) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_assembly.png) |
| 7 | `metagenomic_growth_rate_Calculation` | Yes | `meta` | 150.6s | **Succeeded** | **Imported** (`growth`) | **Delivered** (2 / 231 B) | `superseded` | 0 rows (matches 36 B header-only `coptr_log2ptr.csv`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_growth.png) |
| 8 | `metagenomic_pathogen_identification_marker` | Yes | `meta` | ~540s | **Succeeded** | **Imported** (`strain_meta`) | **Delivered** (4 / 127.8 MB) | `superseded` | 0 SGBs (matches 122 B empty demo marker) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_strain_meta.png) |
| 9 | `metax_classification_abundance_analysis` | Yes | `meta` | 409.8s | **Succeeded** | **Imported** (`metax`) | **Delivered** (2 / 1.2 KB) | `superseded` | 6 viral species + embedded assistant · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_metax.png) |
| 10 | `pathogen_variant_risk_assessment_consensus` | Yes | `genomic` | 127.1s | **Succeeded** | **Imported** (`risk`) | **Delivered** (3 / 49.9 KB) | `unsupported` | H3N2 risk bar chart rendered · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png) |
| 11 | `phi_annotator_genome` | Yes | `genomic` | 77.3s | **Succeeded** | **Imported** (`phi`) | **Delivered** (7 / 8.5 KB) | `superseded` | 0 hits (matches 62 B header-only `phi_summary.tsv`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_genome.png) |
| 12 | `phi_annotator_metagenome` | Yes | `meta` | 148.0s | **Succeeded** | **Imported** (`phi`) | **Delivered** (8 / 13.5 KB) | `superseded` | 3 phenotypes, 1 host, 2 interaction types · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png) |
| 13 | `tcdb_annotator_genome` | Yes | `genomic` | 73.0s | **Succeeded** | **Imported** (`tcdb`) | **Delivered** (8 / 23.0 KB) | `superseded` | 6 families / substrates / TC classes · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png) |
| 14 | `tcdb_annotator_metagenome` | Yes | `meta` | 151.0s | **Succeeded** | **Imported** (`tcdb`) | **Delivered** (8 / 27.6 KB) | `superseded` | 5 families / substrates / TC classes · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_metagenome.png) |
| 15 | `metagenomic_pathogen_identification` | Yes | `meta` | 969.7s | **Succeeded** | **Failed** (`sample_info.run_seconds`) | **Delivered** (6 / 63.9 KB) | `unsupported` | Files in Download menu; no native view · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_detection.png) |
| 16 | `metagenomic_pathogen_identification_kmer` | Yes | `meta` | 467.9s | **Succeeded** | **Failed** (`sample_info.kmer_run_seconds`) | **Delivered** (4 / 21.1 MB) | `unsupported` | Files in Download menu; no native view |
| 17 | `risk_screen` | Yes | `synthetic` | 64.5s | **Succeeded** | **Failed** (`screenmec_result.run_seconds`) | **Delivered** (2 / 224 B) | `unsupported` | `results.zip`, `screenmec.tsv` in Download menu · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_screen.png) |
| 18 | `viral_genome_molecular_typing` | Yes | `genomic` | 537.8s | **Succeeded** | **Failed** (`molecular_typing_result.run_seconds`) | **Delivered** (5 / 104.9 KB) | `unsupported` | Files in Download menu; no native view · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_viral_genome_typing.png) |
| 19 | `viral_read_molecular_typing` | Yes | `meta` | 96.2s | **Succeeded** | **Failed** (`molecular_typing_result.run_seconds`) | **Delivered** (6 / 2.17 MB) | `unsupported` | Files in Download menu; no native view |
| 20 | `metagenomic_read_quality_control` | Yes | `meta` | 95.2s | **Succeeded** | **Failed** (`sample_info.run_seconds`) | **Failed** (`sample_info.run_seconds`) | `failed` | Blocked by `sample_info.run_seconds` |
| 21 | `metagenomic_qc_UniVec_Host` | Yes | `meta` | 132.3s | **Succeeded** | **Failed** (`sample_info.run_seconds`) | **Failed** (`sample_info.run_seconds`) | `failed` | Blocked by `sample_info.run_seconds` |
| 22 | `traceback_covid19` | Yes | `genomic` | >5000s | **Timeout (Running)** | Not run | Not run | — | `combine_fasta` & `run_mafft` done; `run_msa2_mutlist` still running on Cromwell (`370d56e1...`) |
| 23 | `pathogen_variant_risk_assessment` | Yes | `meta` | 28.0s | **Policy Disabled** | Not run | Not run | — | Excluded from BioAgent runtime catalog by workflow safety policy |
| 24 | `genomic_functional_annotation` | **No** (PAO1) | `genomic` | 1229.5s | **Succeeded** | `n/a` | **Delivered** (6 / 6.86 MB) | **Imported** (`FuncAssembly`) | Tabs shown; `Failed to load result` (`func_assembly_result.run_seconds`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png) |
| 25 | `metagenomic_functional_annotation` | **No** (`qc_demo`) | `meta` | 483.6s | **Succeeded** | `n/a` | **Delivered** (8 / 2.07 MB) | **Imported** (`FuncReads`) | Tabs shown; `Failed to load result` (`func_reads_result.run_seconds`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_funcflow.png) |
| 26 | `bacterial_mlst_typing` | **No** (PAO1) | `genomic` | 222.7s | **Succeeded** | `n/a` | **Delivered** (4 / 3.5 KB) | `unsupported` | `results.zip`, `mlst.raw.tsv`, `mlst.summary.tsv`, `mlst.log` in Download menu · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png) |
| 27 | `bacterial_serotype_typing` | **No** (PAO1) | `genomic` | 110.2s | **Succeeded** | `n/a` | **Delivered** (4 / 9.0 KB) | `unsupported` | `results.zip`, `serotype.summary.tsv`, `ectyper.result.tsv`, `ectyper.log` in Download menu · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_serotype_generic.png) |
| 28 | `metagenomic_strain_phylogenetic_analysis` | **No** (upstream) | `meta` | 68.7s | **Cromwell Failed** (`rc=1`) | `n/a` | Not run | — | Upstream demo produced 122 B empty marker; StrainPhlAn requires multi-sample markers |
| 29 | `metatranscriptome_growth_rate_Calculation` | **No** (PAO1 + CoPTR) | `meta` | 100.0s | **Cromwell Failed** (`rc=1`) | `n/a` | Not run | — | `BuildMTRAcDatabase` succeeded (`rc=0`); `MTRAcSampleV2` failed (`rc=1`) on mismatched reads |

*\*`genomic_pathogen_identification` `website_push` delivered all 8 files as attachments (`generic_import: imported`), while `native_imports` reported `unsupported: Duplicate output roles` because `MashIdentify.mash_dist_tsv` is an `Array[File]` with 4 files (`0-mash_dist`..`3-mash_dist`).*

---

## Visual Verification: BioAgent & MSCAN Working Together

### 1. Standalone BioAgent & Embedded MSCAN Assistant

BioAgent's standalone workspace (`http://127.0.0.1:8000/`) displays all `E2E · ...` conversations, tool approval cards, Cromwell job IDs, MSCAN receipts, and remote output artifacts in the right-hand Workspace panel. Inside MSCAN (`http://127.0.0.1:8848/`), clicking **Ask assistant** on `e2e_metax_abundance` (`program=metax`) opens the embedded **MSCAN assistant** drawer with live page context (`Sample: e2e_metax_abundance`, `Tab: metax`, URL) and accurately summarizes all 6 rendered viral taxa (`Chaphamavirus galliform3` 38.08%, `Aveparvovirus galliform1` 22.93%, etc.) while also flagging the visible `run_seconds` SQL error.

| Standalone BioAgent (`genomic_pathogen_identification`) | MSCAN + Embedded BioAgent Assistant (`e2e_metax_abundance`) |
| --- | --- |
| [![Standalone BioAgent workspace and receipts](pipeline_mscan_e2e_2026-12-25/screenshots/agent/agent_session_genomic_detection.png)](pipeline_mscan_e2e_2026-12-25/screenshots/agent/agent_session_genomic_detection.png) | [![MSCAN Metax view with embedded BioAgent assistant](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_embedded_assistant.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_embedded_assistant.png) |

### 2. Native MSCAN Charts & Tables Rendered from Agent Results

MSCAN received and natively rendered interactive charts and paginated tables across bacterial annotation, pathogen identification, SNP calling, risk assessment, PHI-base, and TCDB programs:

| Risk Assessment (`H3N2` stacked bar chart) | Bacterial Biosynthetic Gene Clusters (`255` hits) |
| --- | --- |
| [![MSCAN Risk Assessment chart](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png) | [![MSCAN BacBGC table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png) |

| Bacterial Defense Systems (`6` systems) | Bacterial Secretion Systems (`22` systems) |
| --- | --- |
| [![MSCAN BacDef table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png) | [![MSCAN BacSec table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png) |

| Genomic Taxonomic Identification (`NC_045512.2`) | SNP Calling (`3` variants: 2 nonsyn, 1 stop) |
| --- | --- |
| [![MSCAN Genomic Detection table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png) | [![MSCAN SNP Calling summary](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png) |

| PHI-base Metagenome (`3` phenotypes, `1` host) | TCDB Genome (`6` families / substrates / classes) |
| --- | --- |
| [![MSCAN PHI-base Metagenome](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png) | [![MSCAN TCDB Genome](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png) |

### 3. Generic File Delivery (`Download files`) & Schema-Affected Views

For pipelines without a native MSCAN table (such as `bacterial_mlst_typing` and `bacterial_serotype_typing`) or where native sync failed due to `run_seconds` (such as `risk_screen`), MSCAN still stores and serves every pushed artifact under **Download files**—though the raw SQL exception banner pushes the toolbar horizontally off-screen. For `genomic_functional_annotation` and `metagenomic_functional_annotation`, `website_push` natively imported the results (`FuncAssembly` / `FuncReads`), yet MSCAN's **Functional Annotation** viewer displays `Failed to load result` because its read query selects `run_seconds`.

| Generic Push Downloads (`e2e_bac_mlst`) | Functional Annotation (`e2e_genomic_func_annot` — `Failed to load result`) |
| --- | --- |
| [![MSCAN MLST Download files menu](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png) | [![MSCAN Genomic FuncFlow viewer error](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png) |

---

## Bidirectional Data Interoperability Checks

| Interoperability Path | Tested | Result | Details |
| --- | --- | --- | --- |
| BioAgent → MSCAN `website_result_sync` | 21 pipelines | **14 Pass / 7 Fail** | 100% of failures caused by missing `run_seconds` / `kmer_run_seconds` MySQL columns. |
| BioAgent → MSCAN `website_push` | 25 pipelines | **23 Pass / 2 Fail** | 114 files (190.6 MB) delivered across 23 samples; `FuncAssembly` & `FuncReads` natively imported; 2 QC pushes failed on `sample_info.run_seconds`. |
| MSCAN → BioAgent `website_search` | 2 samples (`e2e_genomic_pathogen_id`, `e2e_metax_abundance`) | **0 Pass / 2 Fail** | Failed with `Unknown column 'run_seconds' in 'field list'` on `func_reads_result`/`func_assembly_result` ([evidence](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json)). |
| MSCAN → BioAgent `website_pull` | 1 delivered file (`result:e11bc669...:64f41f38...`, `summary.tsv`) | **1 Pass / 0 Fail** | Downloaded `356 B` into fresh BioAgent session with exact **SHA-256 match** `fd508a55b23a7ebebbcc326f63a78e7af22637aed5543cf36e416f612a736516` ([evidence](pipeline_mscan_e2e_2026-12-25/evidence/interop_direct_pull.json)). |
| MSCAN → Embedded BioAgent `observePage` | `e2e_metax_abundance` (`metax`) | **Pass** | Embedded assistant read sample ID, program tab, all 6 species rows, and visible error banner accurately. |

---

## Key Findings & Recommended Fixes

| Priority | Component | Observed Issue | Impact & Recommended Fix |
| --- | --- | --- | --- |
| **P0 (Blocker)** | MSCAN MySQL Schema vs `mscan-admin.jar` | Deployed MySQL database is missing `run_seconds` / `kmer_run_seconds` across **5 tables**: `sample_info` (`run_seconds`, `kmer_run_seconds`), `screenmec_result` (`run_seconds`), `molecular_typing_result` (`run_seconds`), `func_reads_result` (`run_seconds`), and `func_assembly_result` (`run_seconds`). | Causes **100% of MSCAN interoperability failures**: 7/7 `result_sync` failures, 2/2 QC `push` failures, 2/2 `website_search` failures, both `funcflow` UI `Failed to load result` errors, and the raw SQL banner breaking toolbar layout on every sample page. **Fix:** Apply a reviewed MySQL schema migration adding the missing timing columns (or remove unmigrated mappings from the entity classes) and sanitize SQL errors in the frontend toolbar. |
| **P1 (High)** | BioAgent Approval Resume (`harness` / OpenAI Agents SDK) | During the initial pass ([first_pass_findings.json](pipeline_mscan_e2e_2026-12-25/evidence/first_pass_findings.json)), **6 / 15 runs** failed immediately on approval with: `Cannot resume a serialized approval checkpoint with output guardrails because the current response boundary cannot be proven.` This occurred whenever `Pipeline2Agent` split example staging and pipeline submission across two sequential `pipeline_specialist` calls. | Breaks interactive approval UX in multi-step pipeline chats. **Fix:** Ensure `Pipeline2Agent` either stages+plans+runs within one specialist call or fix checkpoint serialization/output-guardrail boundary handling in `harness/runtime.py` when resuming nested tool approvals. |
| **P1 (High)** | PR #65 / #66 Pipeline Bundles | The 6 newly added workflows (`bacterial_mlst_typing`, `bacterial_serotype_typing`, `genomic_functional_annotation`, `metagenomic_functional_annotation`, `metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation`) have no bundled `data/input/` example files. | `metagenomic_strain_phylogenetic_analysis` and `metatranscriptome_growth_rate_Calculation` failed on Cromwell due to lacking matched multi-sample markers / metatranscriptomic reads; the other 4 only succeeded by reusing example files from other pipelines. **Fix:** Bundle compact verified example datasets under `data/input/` for all 6 workflows. |
| **P2 (Medium)** | MSCAN `ResultImportService` & Genomic Detection UI | `genomic_pathogen_identification` `website_push` reports `native_imports: unsupported (Duplicate output roles)` because `MashIdentify.mash_dist_tsv` emits 4 files under one `output_key`. On the MSCAN UI (`Taxonomic Identification`), the top `Summary` table shows `—` even though the per-contig table is populated (`NC_045512.2`). | Index array outputs (`output_name` / shard index) cleanly during file import and populate the `Summary` table from `summary.tsv` during `detection` genomic import. |
| **P2 (Medium)** | `traceback_covid19` Runtime & Account Concurrency | `traceback_covid19` (`query.fasta`, 151 KB) remained running >80 min in `run_msa2_mutlist`, occupying 1 of the 2 per-account Cromwell job slots (`Remote job limit reached (2 per account, 16 server-wide)`). | Provide a smaller single-sequence default demo FASTA (e.g., `sars-cov-2_1.fasta`) for quick smoke testing and document the 2-job per-account concurrency quota. |
| **P2 (Medium)** | MSCAN Connector vs BioAgent Policy Alignment | `pathogen_variant_risk_assessment` is advertised in MSCAN's `cromwell_result_sync` registry (23 importers) and `service.catalog()`, but excluded at runtime by BioAgent's safety policy (`Execution is disabled by workflow safety policy`). Meanwhile, `genomic_functional_annotation` and `metagenomic_functional_annotation` are supported by MSCAN `website_push` (`FuncAssembly` / `FuncReads`) but have no direct `cromwell_result_sync` importer yet. | Align catalog policy badges and add direct `cromwell_result_sync` importers for `genomic_functional_annotation` and `metagenomic_functional_annotation` (plus `mlst`/`serotype` if native MSCAN views are planned). |
| **P3 (Low)** | `website_push` Path Selection | On `bacterial_secretion_system_annotation`, the agent initially attempted `website_push` with bare `results.zip` (failing with `Selected file is not available in this session: results.zip`) before succeeding with `pipeline-bundles/<job_id>/results.zip`. | Reinforce the full `pipeline-bundles/<job_id>/results.zip` path in the tool hint or auto-resolve `results.zip` when only one completed job exists in the session. |

---

## Packaged Evidence & Snapshots

All raw evidence, logs, and screenshots are preserved under [`docs/test_reports/pipeline_mscan_e2e_2026-12-25/`](pipeline_mscan_e2e_2026-12-25/):

- **Structured Evidence:**
  - [`evidence/pipeline_matrix.csv`](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv) — full 29-row execution & interoperability table
  - [`evidence/summary.json`](pipeline_mscan_e2e_2026-12-25/evidence/summary.json) — aggregate counts and normalized records
  - [`evidence/run_results.json`](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json) — complete agent answers, session IDs, and MSCAN bridge command receipts
  - [`evidence/first_pass_findings.json`](pipeline_mscan_e2e_2026-12-25/evidence/first_pass_findings.json) — captured evidence of the 6 approval-checkpoint guardrail resume errors and 2-job account limit checks
  - [`evidence/interop_roundtrip.json`](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json) & [`evidence/interop_direct_pull.json`](pipeline_mscan_e2e_2026-12-25/evidence/interop_direct_pull.json) — bidirectional search & SHA-256 pull checks
  - [`evidence/ui_snapshots.json`](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json) — DOM, chart/table, Download-menu, and embedded-assistant checks
  - [`evidence/logs/`](pipeline_mscan_e2e_2026-12-25/evidence/logs/) — per-pipeline BioAgent event logs
- **Screenshots (25 PNGs):**
  - BioAgent (`screenshots/agent/`): `agent_home_sessions.png`, `agent_session_genomic_detection.png`
  - MSCAN (`screenshots/mscan/`): `mscan_home.png`, `mscan_embedded_assistant.png`, `mscan_genomic_detection.png`, `mscan_metax.png`, `mscan_strain_meta.png`, `mscan_growth.png`, `mscan_meta_assembly.png`, `mscan_meta_funcflow.png`, `mscan_genomic_funcflow.png`, `mscan_bacdef.png`, `mscan_bacsec.png`, `mscan_bacbgc.png`, `mscan_snp.png`, `mscan_risk_consensus.png`, `mscan_phi_genome.png`, `mscan_phi_metagenome.png`, `mscan_tcdb_genome.png`, `mscan_tcdb_metagenome.png`, `mscan_risk_screen.png`, `mscan_mlst_generic.png`, `mscan_serotype_generic.png`, `mscan_viral_genome_typing.png`, `mscan_meta_detection.png`
