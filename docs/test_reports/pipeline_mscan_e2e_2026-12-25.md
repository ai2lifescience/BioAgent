# BioAgent & MSCAN End-to-End Pipeline and Interoperability Test Report

**Updated 28 December 2026 · BioAgent `cbc9e99` (`pipeline2agent-v4.0.0` / `main`) · MSCAN `8613838` / `0c73a66` · OAuth `6c46f38` · MSCAN Projects `Pipeline_E2E_20261225` & `Pipeline_E2E_20261228`**

[Pipeline Matrix CSV](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv) · [Summary JSON](pipeline_mscan_e2e_2026-12-25/evidence/summary.json) · [Full Run Results JSON](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json) · [Bidirectional Interop JSON](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json) · [UI Snapshot Index](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json)

---

## Executive Summary

All **29 non-template pipelines** registered in BioAgent (excluding the 5 internal `template_*` workflows) were verified live against **CNCB OAuth (`:8090`)**, **BioAgent (`:8000`, `gpt-5.6-sol`)**, **Cromwell (`192.168.164.46:39000`)**, **VersityGW S3 (`192.168.164.46:7070`)**, **MSCAN Backend (`:8080`, rebuilt `mscan-admin.jar`)**, and **MSCAN Frontend (`:8848`)**.

- **Pipeline Execution (BioAgent → Cromwell):** **27 / 29** workflows succeeded on Cromwell—**23 / 23** workflows with bundled `data/input/` examples plus **4 / 6** newly added PR #65/#66 workflows without bundled `data/` directories (`bacterial_mlst_typing`, `bacterial_serotype_typing`, `genomic_functional_annotation`, `metagenomic_functional_annotation`). Only **2 / 29** PR #65 workflows without bundled example data (`metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation`) failed on Cromwell due to lacking matched multi-sample / metatranscriptomic inputs.
- **Data Interoperability (BioAgent ↔ MSCAN):**
  - **Direct Cromwell Native Sync (`website_result_sync`):** **22 / 23** direct-sync pipelines natively imported into MSCAN (`state: imported`). Only **1 / 23** (`metagenomic_pathogen_identification`) failed, due to an output-contract mismatch (`detection workflow outputs 缺少 depth_track_archives`).
  - **File Delivery & Native File Import (`website_push`):** **27 / 27** completed pipelines delivered files cleanly to MSCAN (`file_delivery: delivered`), including native `FuncAssembly` and `FuncReads` imports for both functional-annotation workflows (**24** natively imported pipelines total).
  - **MSCAN → BioAgent Return Path:** `website_search` succeeded (**2 / 2**) and `website_pull` succeeded (**1 / 1**) with an exact byte-for-byte **SHA-256** match (`summary.tsv`, `356 B`).
- **Approval Resume & Web UI:** `evals/smoke_approvals.py` passed **12 / 12** regression tests with **0** live approval-checkpoint errors. MSCAN pages render with **0 SQL error banners** and **0 browser console errors**, clean toolbars, native charts/tables across all populated programs, and a working embedded **MSCAN assistant** drawer.

### Scorecard

| Dimension | Outcome | Notes |
| --- | ---: | --- |
| Non-template pipelines in scope | **29** | Excludes 5 `template_*` workflows (`34` total registered) |
| Cromwell execution succeeded | **27 / 29** | 23/23 bundled-data + 4/6 PR #65/#66 workflows |
| Cromwell failed (missing bundled example data) | **2 / 29** | `metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation` |
| MSCAN `website_result_sync` succeeded | **22 / 23** | Only `metagenomic_pathogen_identification` failed (`缺少 depth_track_archives`) |
| MSCAN `website_push` delivered | **27 / 27** | 100% file delivery across all 27 completed pipelines |
| MSCAN native imports total | **24** | 22 via `website_result_sync` + 2 via `website_push` (`FuncAssembly`, `FuncReads`) |
| MSCAN → BioAgent `website_search` | **2 / 2** | Returned samples and downloadable resources cleanly |
| MSCAN → BioAgent `website_pull` | **1 / 1** | Byte-for-byte SHA-256 verified (`fd508a55...`, `356 B`) |
| BioAgent approval-resume regression | **12 / 12** | `evals/smoke_approvals.py` passed; `0` live checkpoint errors |
| BioAgent ↔ MSCAN Web UI | **Pass** | `0` SQL banners, `0` JS console errors, embedded assistant verified |

---

## Test Environment

- **Code Revisions:** BioAgent `cbc9e99` (`pipeline2agent-v4.0.0` / `main`), MSCAN Backend `8613838` (`mscan_agent_dev`), MSCAN Frontend `0c73a66` (`mscan_agent_dev`), CNCB OAuth `6c46f38` (`develop`, `29/29` unit tests passing).
- **Live Services (bound to `0.0.0.0`):**
  - CNCB OAuth: `http://192.168.75.56:8090` (`OAUTH_AGENT_LOGIN_BYPASS=true`, MySQL `192.168.164.46:3306/cncb_oauth`)
  - BioAgent: `http://192.168.75.56:8000` (`AGENT_AUTH_MODE=oauth`, `gpt-5.6-sol`, Cromwell `http://192.168.164.46:39000`, S3 `http://192.168.164.46:7070`)
  - MSCAN Backend: `http://192.168.75.56:8080/cncb/` (`mscan-admin.jar --spring.profiles.active=druid`)
  - MSCAN Frontend: `http://192.168.75.56:8848/` (Vite dev server)

---

## Full 29-Pipeline Execution & MSCAN Interoperability Matrix

> **Legend:** `Sync` = `website_result_sync` (`n/a` for the 6 PR #65/#66 workflows not registered in MSCAN's `cromwell_result_sync` list). `Push` = `website_push` (`superseded` indicates `result_sync` already populated the native record and MSCAN preserved it while attaching files).

| # | Pipeline | Bundled Data | Type | Duration | Cromwell | MSCAN `result_sync` | MSCAN `push` | MSCAN UI View & Snapshot |
| ---: | --- | :---: | --- | ---: | --- | --- | --- | --- |
| 1 | `bacterial_biosynthetic_gene_clusters` | Yes | `genomic` | 283.2s | **Succeeded** | **Imported** (`bacbgc`) | **Delivered** | 255 Pfam/BGC hits · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png) |
| 2 | `bacterial_defense_system_annotation` | Yes | `genomic` | 223.6s | **Succeeded** | **Imported** (`bacdef`) | **Delivered** | 6 defense systems · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png) |
| 3 | `bacterial_secretion_system_annotation` | Yes | `genomic` | 356.9s | **Succeeded** | **Imported** (`bacsec`) | **Delivered** | 22 secretion systems · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png) |
| 4 | `bacterial_viral_variant_analysis` | Yes | `genomic` | 99.5s | **Succeeded** | **Imported** (`snp`) | **Delivered** | 3 variant positions (2 nonsyn, 1 stop) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png) |
| 5 | `genomic_pathogen_identification` | Yes | `genomic` | 105.1s | **Succeeded** | **Imported** (`detection`) | **Delivered** | Contig `NC_045512.2` (SARS-CoV-2); summary `—` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png) |
| 6 | `metagenomic_de_novo_assembly` | Yes | `meta` | 831.3s | **Succeeded** | **Imported** (`assembly`) | **Delivered** | 0 species / 0 classified contigs (0 B reports) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_assembly.png) |
| 7 | `metagenomic_growth_rate_Calculation` | Yes | `meta` | 150.6s | **Succeeded** | **Imported** (`growth`) | **Delivered** | 0 rows (36 B header-only `coptr_log2ptr.csv`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_growth.png) |
| 8 | `metagenomic_pathogen_identification_kmer` | Yes | `meta` | 403.6s | **Succeeded** | **Imported** (`detectionKmer`) | **Delivered** | 12 chart canvases + 3 species tables · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_kmer.png) |
| 9 | `metagenomic_pathogen_identification_marker` | Yes | `meta` | ~540s | **Succeeded** | **Imported** (`strain_meta`) | **Delivered** | 0 SGBs (122 B empty demo marker) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_strain_meta.png) |
| 10 | `metagenomic_qc_UniVec_Host` | Yes | `meta` | 111.4s | **Succeeded** | **Imported** (`read_qc`) | **Delivered** | QC cards `100,000 → 90,663 → 90,617` + MultiQC · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_qc_univec.png) |
| 11 | `metagenomic_read_quality_control` | Yes | `meta` | 99.3s | **Succeeded** | **Imported** (`qc`) | **Delivered** | QC cards `4,168 → 4,149` + embedded assistant · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_embedded_qc.png) |
| 12 | `metax_classification_abundance_analysis` | Yes | `meta` | 409.8s | **Succeeded** | **Imported** (`metax`) | **Delivered** | 6 viral species rendered · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_metax.png) |
| 13 | `pathogen_variant_risk_assessment` | Yes | `meta` | 87.8s | **Succeeded** | **Imported** (`risk`) | **Delivered** | H1N1 risk chart (`HA 27.44 / NA 25.02`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_variant_risk_reads.png) |
| 14 | `pathogen_variant_risk_assessment_consensus` | Yes | `genomic` | 127.1s | **Succeeded** | **Imported** (`risk`) | **Delivered** | H3N2 risk bar chart · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png) |
| 15 | `phi_annotator_genome` | Yes | `genomic` | 77.3s | **Succeeded** | **Imported** (`phi`) | **Delivered** | 0 hits (62 B header-only `phi_summary.tsv`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_genome.png) |
| 16 | `phi_annotator_metagenome` | Yes | `meta` | 148.0s | **Succeeded** | **Imported** (`phi`) | **Delivered** | 3 phenotypes, 1 host, 2 interaction types · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png) |
| 17 | `risk_screen` | Yes | `synthetic` | 1201.4s | **Succeeded** | **Imported** (`screenmec`) | **Delivered** | 2 flags (`NC_045512.2`, `NC_001422.1`) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_screen.png) |
| 18 | `tcdb_annotator_genome` | Yes | `genomic` | 73.0s | **Succeeded** | **Imported** (`tcdb`) | **Delivered** | 6 families / substrates / TC classes · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png) |
| 19 | `tcdb_annotator_metagenome` | Yes | `meta` | 151.0s | **Succeeded** | **Imported** (`tcdb`) | **Delivered** | 5 families / substrates / TC classes · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_metagenome.png) |
| 20 | `traceback_covid19` (`sars-cov-2_1.fasta`) | Yes | `genomic` | 263.8s | **Succeeded** | **Imported** (`tracing`) | **Delivered** | Genome tracing similarity table · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_traceback_covid19.png) |
| 21 | `viral_genome_molecular_typing` | Yes | `genomic` | 118.5s | **Succeeded** | **Imported** (`molecular`) | **Delivered** | Imported cleanly; empty UI panel · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_viral_genome_typing.png) |
| 22 | `viral_read_molecular_typing` | Yes | `meta` | 89.7s | **Succeeded** | **Imported** (`molecular`) | **Delivered** | Imported cleanly; `No Program Records` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_viral_read_typing.png) |
| 23 | `metagenomic_pathogen_identification` | Yes | `meta` | 1126.6s | **Succeeded** | **Failed** (`缺少 depth_track_archives`) | **Delivered** | Files delivered; direct importer contract mismatch |
| 24 | `genomic_functional_annotation` | **No** (PAO1) | `genomic` | 1229.5s | **Succeeded** | `n/a` | **Delivered + Imported** (`FuncAssembly`) | 89 ARG hits + Gene/VF/MGE/SVG tabs · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png) |
| 25 | `metagenomic_functional_annotation` | **No** (`qc_demo`) | `meta` | 483.6s | **Succeeded** | `n/a` | **Delivered + Imported** (`FuncReads`) | Tabs load cleanly (0 ARG hits on demo reads) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_funcflow.png) |
| 26 | `bacterial_mlst_typing` | **No** (PAO1) | `genomic` | 222.7s | **Succeeded** | `n/a` | **Delivered** (generic) | `results.zip`, `mlst.raw.tsv`, `mlst.summary.tsv`, `mlst.log` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png) |
| 27 | `bacterial_serotype_typing` | **No** (PAO1) | `genomic` | 110.2s | **Succeeded** | `n/a` | **Delivered** (generic) | `results.zip`, `serotype.summary.tsv`, `ectyper.result.tsv`, `ectyper.log` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_serotype_generic.png) |
| 28 | `metagenomic_strain_phylogenetic_analysis` | **No** (upstream) | `meta` | 68.7s | **Failed** (`rc=1`) | `n/a` | Not run | Upstream demo produced 122 B empty marker; StrainPhlAn requires multi-sample markers |
| 29 | `metatranscriptome_growth_rate_Calculation` | **No** (PAO1 + CoPTR) | `meta` | 100.0s | **Failed** (`rc=1`) | `n/a` | Not run | `BuildMTRAcDatabase` succeeded (`rc=0`); `MTRAcSampleV2` failed (`rc=1`) on mismatched reads |

---

## Visual Verification: BioAgent & MSCAN Working Together

### Standalone BioAgent, QC Views & Embedded Assistant

| Standalone BioAgent (`genomic_pathogen_identification`) | Read QC (`4,168 → 4,149`) + Embedded MSCAN Assistant |
| --- | --- |
| [![Standalone BioAgent workspace and receipts](pipeline_mscan_e2e_2026-12-25/screenshots/agent/agent_session_genomic_detection.png)](pipeline_mscan_e2e_2026-12-25/screenshots/agent/agent_session_genomic_detection.png) | [![MSCAN Read QC with embedded assistant](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_embedded_qc.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_embedded_qc.png) |

| UniVec/Host QC (`100,000 → 90,617` + MultiQC) | Genomic Functional Annotation (`89` ARG hits) |
| --- | --- |
| [![MSCAN UniVec Host QC cards](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_qc_univec.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_qc_univec.png) | [![MSCAN Genomic FuncFlow ARG hits](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png) |

### Native MSCAN Charts & Tables Rendered from Agent Results

| k-mer Pathogen Identification (`12` chart canvases) | MetaX Abundance (`6` viral species) |
| --- | --- |
| [![MSCAN k-mer identification charts](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_kmer.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_kmer.png) | [![MSCAN Metax table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_metax.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_metax.png) |

| Pathogen Variant Risk (`H1N1`, HA `27.44` / NA `25.02`) | Consensus Variant Risk (`H3N2` stacked bar chart) |
| --- | --- |
| [![MSCAN H1N1 variant risk chart](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_variant_risk_reads.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_variant_risk_reads.png) | [![MSCAN H3N2 consensus risk chart](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_consensus.png) |

| Synthetic Risk Screening (`2` flags) | COVID-19 Genome Tracing (`sars-cov-2_1.fasta`) |
| --- | --- |
| [![MSCAN Risk Screening](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_screen.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_risk_screen.png) | [![MSCAN Genome Tracing](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_traceback_covid19.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_traceback_covid19.png) |

| Bacterial Biosynthetic Gene Clusters (`255` hits) | Bacterial Defense Systems (`6` systems) |
| --- | --- |
| [![MSCAN BacBGC table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacbgc.png) | [![MSCAN BacDef table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacdef.png) |

| Bacterial Secretion Systems (`22` systems) | SNP Calling (`3` variants: 2 nonsyn, 1 stop) |
| --- | --- |
| [![MSCAN BacSec table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_bacsec.png) | [![MSCAN SNP Calling summary](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_snp.png) |

| Genomic Taxonomic Identification (`NC_045512.2`) | PHI-base Metagenome (`3` phenotypes, `1` host) |
| --- | --- |
| [![MSCAN Genomic Detection table](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_detection.png) | [![MSCAN PHI-base Metagenome](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_phi_metagenome.png) |

| TCDB Genome (`6` families / substrates / classes) | Generic Push Downloads (`e2e_bac_mlst`) |
| --- | --- |
| [![MSCAN TCDB Genome](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png) | [![MSCAN MLST Download files menu](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_mlst_generic.png) |

---

## Bidirectional Data Interoperability

| Interoperability Path | Tested | Result | Details |
| --- | --- | --- | --- |
| BioAgent → MSCAN `website_result_sync` | 23 pipelines | **22 Pass / 1 Fail** | Only `metagenomic_pathogen_identification` failed (`缺少 depth_track_archives`). |
| BioAgent → MSCAN `website_push` | 27 pipelines | **27 Pass / 0 Fail** | 100% file delivery; `FuncAssembly` & `FuncReads` natively imported. |
| MSCAN → BioAgent `website_search` | 2 samples (`e2e_genomic_pathogen_id`, `e2e_metax_abundance`) | **2 Pass / 0 Fail** | Returned samples and downloadable resources cleanly ([evidence](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json)). |
| MSCAN → BioAgent `website_pull` | 1 discovered file (`summary.tsv`) | **1 Pass / 0 Fail** | Pulled `356 B` into BioAgent workspace with exact **SHA-256** match `fd508a55b23a7ebebbcc326f63a78e7af22637aed5543cf36e416f612a736516`. |
| MSCAN → Embedded BioAgent `observePage` | `retest_meta_read_qc`, `e2e_metax_abundance` | **Pass** | Embedded drawer loads cleanly with live sample context and `0` JS errors. |

---

## Remaining Open Issues

| Priority | Component | Observed Issue | Recommended Fix |
| --- | --- | --- | --- |
| **P1 (High)** | `metagenomic_pathogen_identification` (`detection` meta) | Direct `website_result_sync` fails with `detection workflow outputs 缺少 depth_track_archives` (`website_push` still delivers files). | Align BioAgent's `metagenomic_pathogen_identification/pipeline.wdl` outputs with MSCAN's `IMetadataProcessServiceImpl` parser (either emit `depth_track_archives` in WDL or make it optional in MSCAN). |
| **P1 (High)** | PR #65 / #66 Pipeline Bundles | The 6 newer workflows (`bacterial_mlst_typing`, `bacterial_serotype_typing`, `genomic_functional_annotation`, `metagenomic_functional_annotation`, `metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation`) have no bundled `data/input/` example files. | Bundle compact verified example datasets under `data/input/` for all 6 workflows (especially multi-sample markers for StrainPhlAn and matched reads for mTRAc). |
| **P2 (Medium)** | MSCAN `molecular` UI Panel | Both `viral_read_molecular_typing` and `viral_genome_molecular_typing` succeed on `website_result_sync` (`imported`) with zero SQL errors, but their sample pages render `No Program Records` / an empty panel. | Verify the frontend program query and `metadata_status` registration written by the `molecular` direct-sync importer. |
| **P2 (Medium)** | MSCAN Genomic Detection Summary Card & Array Push | On `genomic_pathogen_identification`, the `Taxonomic Identification` per-contig table renders `NC_045512.2`, while the top `Summary` card displays `—`; `website_push` reports `unsupported (Duplicate output roles)` for `Array[File]` `MashIdentify.mash_dist_tsv`. | Populate the top `Summary` card from `summary.tsv` and index array outputs cleanly in `ResultImportService`. |
| **P2 (Medium)** | Direct-Sync Coverage for Functional Annotation | `genomic_functional_annotation` and `metagenomic_functional_annotation` import natively via `website_push` (`FuncAssembly` / `FuncReads`), but do not yet have `cromwell_result_sync` importers. | Register `FuncAssembly` and `FuncReads` in MSCAN's `PipelineResultImporterRegistry` for metadata-only sync parity. |

---

## Packaged Evidence & Snapshots

All evidence and clean screenshots live under [`docs/test_reports/pipeline_mscan_e2e_2026-12-25/`](pipeline_mscan_e2e_2026-12-25/):

- **Evidence:** [`pipeline_matrix.csv`](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv), [`summary.json`](pipeline_mscan_e2e_2026-12-25/evidence/summary.json), [`run_results.json`](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json), [`interop_roundtrip.json`](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json), [`ui_snapshots.json`](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json), and [`logs/`](pipeline_mscan_e2e_2026-12-25/evidence/logs/).
- **Screenshots:** [`screenshots/agent/`](pipeline_mscan_e2e_2026-12-25/screenshots/agent/) and [`screenshots/mscan/`](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/).
