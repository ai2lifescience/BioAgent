# BioAgent & MSCAN End-to-End Pipeline and Interoperability Test Report

**Updated 29 December 2026 · BioAgent** `cbc9e99` **(**`pipeline2agent-v4.0.0` **/** `main`**) · MSCAN** `8613838` **/** `0c73a66` **· OAuth** `6c46f38` **· MSCAN Projects** `Pipeline_E2E_20261225` **&** `Pipeline_E2E_20261228`

[Pipeline Matrix CSV](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv) · [Summary JSON](pipeline_mscan_e2e_2026-12-25/evidence/summary.json) · [Full Run Results JSON](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json) · [Bidirectional Interop JSON](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json) · [UI Snapshot Index](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json)

---

## Pipeline status and pending tests

**All 29 pipelines have completed successfully at least once** across the [25 December benchmark](#full-29-pipeline-execution--mscan-interoperability-matrix) and subsequent runs. The tester confirmed the metatranscriptome growth rate run. Saved MSCAN receipts and benchmark records confirm native imports for **27 of 29 pipelines**.

**Two pipelines need follow-up on delivery or output.** One import is blocked and one archive awaits verification. The metatranscriptome run also needs its job ID and MSCAN status documented.

### Growth rate runs

Both growth rate pipelines completed successfully. The table distinguishes the evidence for each run.

| Pipeline | Execution | MSCAN import |
| --- | --- | --- |
| `metatranscriptome_growth_rate_Calculation` | **Succeeded**, confirmed by the tester after the 25 December benchmark. The follow-up job ID is unavailable in the saved records. | Unverified |
| `metagenomic_growth_rate_Calculation` | **Succeeded**, job `11c4a83ca8a6430c84de48b35c31d394` on 29 December. | Imported as `coptr_l_gasseri` |

### MSCAN import blocked (1)

| Status | Pipeline | Recorded outcome | Next check |
| --- | --- | --- | --- |
| Import blocked | `metagenomic_strain_phylogenetic_analysis` | Job `c5873fb5` completed on 29 December at 11:15 (UTC+8) with five samples. BioAgent reported that MSCAN has no importer for this pipeline. | Verify MSCAN delivery when an importer is available. |

BioAgent listed two outputs, `print_clades_only.tsv` and `strainphlan_results.tar.gz`, in `pipeline-bundles/c5873fb55fb84e15b60dd592b50829cb/results.zip`. The five uploads belong to this rerun. The separate 28 December archive check below remains open.

### Awaiting output verification (1)

MSCAN confirmed the import. The saved conversation does not establish whether the archive contains usable records.

| Status | Pipeline | Recorded outcome | Next check |
| --- | --- | --- | --- |
| Output check pending | `metagenomic_pathogen_identification_marker` | The 28 December profile for `bcb9f023` reported SGB4933. The workspace lists a 15.6 KB consensus marker archive and confirms MSCAN import. | Verify the records inside `consensus_marker.json.bz2`. The profile and archive size alone cannot confirm its contents. |

### Bundled example coverage

All 29 pipelines now have files under `data/input/`. For five of the six pipelines that used external inputs in the benchmark, the bundled files [match successful job inputs](#example-data-coverage). The successful metatranscriptome run still needs a job ID to verify which files it used.

### Completed and synchronized on follow-up

The five pipelines below completed successfully and synchronized with MSCAN. The table pairs each job with its import receipt. Times show job completion in China (UTC+8).

| Pipeline | Successful job | Transfer ID | MSCAN sample and type | Completion and evidence |
| --- | --- | --- | --- | --- |
| `genomic_pathogen_identification` | `7c31bc21` | `84160dd709ba44c3802b7e61b2ef7c77` | `SAMPLE_H1N1` (`genomic`) | 29 Dec, 10:40. MSCAN confirmed the detection import. |
| `viral_genome_molecular_typing` | `1306f797` | `13443ad2ac744bf5821ddc29a3d57d76` | `H1N1_molecular_typing_SAMPLE` (`genomic`) | 29 Dec, 10:47. MSCAN confirmed the molecular typing import. |
| `metagenomic_growth_rate_Calculation` | `11c4a83ca8a6430c84de48b35c31d394` | `d2087ebe57a04a80b8222e8b406fd79c` | `coptr_l_gasseri` (`meta`) | 29 Dec, 10:56. The single-assembly run produced `coptr_log2ptr.csv` with log2(PTR) **1.1896**. MSCAN confirmed the `growth` import. |
| `viral_read_molecular_typing` | `09ee8c81` | `bd54cc98f2d44dc6972746a1983f5e96` | `H1N1_molecular_typing_20261228` (`shortReads`) | 28 Dec, 19:18. Earlier job `b7f940e3` imported a different sample into `meta`. |
| `metagenomic_de_novo_assembly` | `ff42bbee` | `14ae1597e98c4eaa890a8b5be17edda3` | `assembly_sample` (`meta`) | 28 Dec, 17:36. Both contig and species reports contained data. |

The 29 December receipts cover genomic identification, viral genome typing and metagenomic growth rate calculation. For viral read typing and assembly, the latest saved receipts date to 28 December. The historical tables below retain the observations for each original sample.

### Confirmed follow-up results

- **Typing and detection.** MSCAN confirmed imports for `bacterial_mlst_typing` (`88a42aec`), `bacterial_serotype_typing` (`43a25303`) and `metagenomic_pathogen_identification` (`dd4fec0c`).
- **Functional annotation.** Both `genomic_functional_annotation` (`942e31e0`) and `metagenomic_functional_annotation` (`b5b7f569`) have successful `result_sync` receipts under `funcflow` on 28 December. The matrix records the original file imports.

---

## BioAgent session results for 28 December 2026

**15 jobs succeeded across 12 pipelines.** At 09:52 China time (UTC+8) on 29 December, the [BioAgent workspace](http://localhost:8000/) listed 15 saved conversations. The latest update was the alignment import confirmation at 19:27 on 28 December.

**MSCAN imported 13 of the 15 successful jobs.** All 13 jobs submitted for synchronization have a matching import receipt. The two CoPTR runs produced no growth estimates and had no recorded sync request.

### Alignment import

Job `dd4fec0c` ran from 18:41 to 19:16 on 28 December (UTC+8). Cromwell workflow `d3b93180-d920-4a3d-a7f9-20ec5067dd35` produced all four `depth_track_archives` files (31,174, 21,111, 4,703 and 9,142 bytes). At 19:27 MSCAN confirmed the import for `detection_sample_2B24012_C1_FA130T`.

### Execution and results

The table lists the 15 successful jobs by completion time on 28 December (UTC+8). Job IDs use eight-character prefixes. The last column shows the sample name and actual MSCAN data type.

| Time (UTC+8) | Pipeline | BioAgent job | Recorded result | MSCAN import |
| --- | --- | --- | --- | --- |
| 14:17 | `bacterial_serotype_typing` | `43a25303` | Predicted serotype `I 4,[5],12:i:-`. | **Imported** `Salmonella_enterica_subspecies_enterica` (`shortReads`) |
| 14:42 | `metagenomic_growth_rate_Calculation` | `6b08805b` | 38 B CSV, header only. No estimates. | No sync recorded |
| 14:56 | `metagenomic_functional_annotation` | `b5b7f569` | Five preliminary ARG matches with 2.8–22.1% alignment coverage. No hits reported for the other categories. | **Imported** `function_annotation_test` (`meta`) |
| 15:09 | `genomic_functional_annotation` | `942e31e0` | One high-quality MGE call. The ARG and virulence-factor tables had no hits. | **Imported** `function_annotation_test1` (`genomic`) |
| 15:20 | `phi_annotator_metagenome` | `834d36f0` | 3,563,062 reads searched, 8,412 filtered alignments and 2,268 annotated rows. | **Imported** `SRR3405414` (`meta`) |
| 15:37 | `bacterial_mlst_typing` | `88a42aec` | Returned *Staphylococcus aureus* ST8 with seven allele calls. | **Imported** `Staphylococcus aureus ST8` (`shortReads`) |
| 16:02 | `metagenomic_de_novo_assembly` | `5c7b6b07` | `V-MF01_T050K_L075_N03_P034.fastq.gz` produced a 15,560,952 B FASTA. Contig and species reports were 0 B and 0 B, respectively. | **Imported** `assembly_test` (`meta`) |
| 16:27 | `metagenomic_growth_rate_Calculation` | `2b3522cf` | 38 B CSV, header only. No estimates. | No sync recorded |
| 17:36 | `metagenomic_de_novo_assembly` | `ff42bbee` | `assembly_demo.fastq.gz` produced a 14,465 B FASTA. Contig and species reports were 7,757 B and 2,598 B, respectively. | **Imported** `assembly_sample` (`meta`) |
| 17:38 | `pathogen_variant_risk_assessment` | `086d4214` | All eight segments covered. The report (59,926 B), coverage table and archive were available. | **Imported** `risk_demo_h1n1_variant_risk` (`meta`) |
| 18:13 | `viral_read_molecular_typing` | `b7f940e3` | H1N1 clade `C.1.9` with 38.98% coverage and mean depth 3.28×. The pipeline rated quality `good`. | **Imported** `H1N1_C1_9_SAMPLE` (`meta`) |
| 18:13 | `viral_genome_molecular_typing` | `f8e8b4bd` | H1N1 clade and subclade `unassigned`. The pipeline rated quality `bad` despite 100% reported coverage. | **Imported** `H1N1_molecular_typing_SAMPLE` (`genomic`) |
| 18:37 | `metagenomic_pathogen_identification_marker` | `bcb9f023` | BioAgent reported 131,089 reads processed and *Agathobacter rectalis* (SGB4933) at 100% relative abundance. The workspace listed `profile.txt`, `sam.bz2` and `consensus_marker.json.bz2` (15.6 KB). | **Imported** `M2_58_ST_marker` (`meta`) |
| 19:16 | `metagenomic_pathogen_identification` | `dd4fec0c` | BioAgent reported 151 mapped microbial reads (58 bacterial, 19 fungal, 40 parasitic and 34 viral). The workspace listed five reports and four depth-track archives. | **Imported** `detection_sample_2B24012_C1_FA130T` (`meta`) |
| 19:18 | `viral_read_molecular_typing` | `09ee8c81` | Five files. The read run reported clade `C.1.9` and quality `good`. | **Imported** `H1N1_molecular_typing_20261228` (`shortReads`) **Requested `meta`** |

### Output checks

- **Growth rate.** The two 28 December runs used the same reads and returned header-only CSVs. The 29 December run (`11c4a83c`) used the single-assembly workflow and returned a log2(PTR) estimate of **1.1896**. MSCAN confirmed the import.
- **Assembly.** MSCAN imported both assembly runs. Job `ff42bbee` produced populated contig and species reports for `assembly_sample`. Both reports for `assembly_test` were empty.
- **Molecular typing.** The two read runs returned the same clade. The genome result remained unassigned. A read-only MSCAN database check matched each of the three imported samples to an active Molecular Typing result and a successful Program status under the same owner. The 29 December follow-up confirms synchronization for both typing pipelines.

### MSCAN synchronization receipts

**MSCAN imported 13 distinct Cromwell workflows across 11 pipelines.** The table lists one completed transfer per workflow.

**28 December destinations.** The receipts show `meta` for `b7f940e3` and `shortReads` for `09ee8c81`. The saved receipts do not show a change of destination for the latter job.

Two MSCAN projects share the name `bioagent`. The two genomic imports used project `a799526820673a34bf14d97ee7a16a3d`. The other 11 imports used `643e29ef305b38e5b818d6b6b71f43e1`.

| BioAgent job | MSCAN program | Completed transfer ID |
| --- | --- | --- |
| `43a25303` | `serotype` | `0e3202b961b1440999273bd059c3d913` |
| `b5b7f569` | `funcflow` | `ad899ed18b7c49bc82d23528af622b5a` |
| `942e31e0` | `funcflow` | `34ba4df8202044cb98c1fc904242f47f` |
| `834d36f0` | `phi` | `8b7fdb27893f4f6e8a359750038c5214` |
| `88a42aec` | `mlst` | `4927092f78e34da6a61c0c73345468ae` |
| `5c7b6b07` | `assembly` | `25e2b6d88fb245fb8b178adadc6ef8ec` |
| `ff42bbee` | `assembly` | `14ae1597e98c4eaa890a8b5be17edda3` |
| `086d4214` | `risk` | `fef00163e518423fab311fe8f4784768` |
| `b7f940e3` | `molecular` | `5ea92d46ae3748d4bfd405ceeb5bb1a9` |
| `f8e8b4bd` | `molecular` | `05f985fd487c4ff89b2f311c7158cf57` |
| `bcb9f023` | `strain_meta` | `7f6d8d611d93430d8269e0ab93efb631` |
| `dd4fec0c` | `detection` | `9fa80a9a610c4361bf1b1f7994d401a8` |
| `09ee8c81` | `molecular` | `bd54cc98f2d44dc6972746a1983f5e96` |

The session results match BioAgent jobs to MSCAN receipts by Cromwell workflow ID. The benchmark below lists the 25 December results and dates subsequent import confirmations separately.

## Local file check (28 December 2026)

All seven files in `F:\Desktop\test_data` decompressed to nonzero byte counts and passed gzip integrity checks. The 29 December growth-rate run produced an estimate with the single-assembly workflow.

| Folder | File | Compressed bytes | Decompressed bytes | gzip |
| --- | --- | ---: | ---: | --- |
| assembly | `V-MF01_T050K_L075_N03_P034.fastq.gz` | 135,598,510 | 418,885,071 | Pass |
| functional_annotation | `H3N2_5.fastq.gz` | 14,423,300 | 39,967,061 | Pass |
| growth | `coptr_l_gasseri.fq.gz` | 9,535,047 | 46,512,505 | Pass |
| mlst | `Staphylococcus aureus.fastq.gz` | 83,151,394 | 599,436,924 | Pass |
| phi | `SRR3405414-1.fastq.gz` | 304,557,089 | 1,127,268,446 | Pass |
| phi | `SRR3405414-2.fastq.gz` | 319,771,580 | 1,127,268,446 | Pass |
| serotype | `Salmonella enterica subspecies enterica.fastq.gz` | 48,243,273 | 579,850,380 | Pass |

The local check establishes file integrity. The session table above records execution and import outcomes.

---

## Executive Summary of the Earlier 29-Pipeline Test

All **29 non-template pipelines** registered in BioAgent (excluding the 5 internal `template_`* workflows) were verified live against **CNCB OAuth (**`:8090`**)**, **BioAgent (**`:8000`**,** `gpt-5.6-sol`**)**, **Cromwell (**`192.168.164.46:39000`**)**, **VersityGW S3 (**`192.168.164.46:7070`**)**, **MSCAN Backend (**`:8080`**, rebuilt** `mscan-admin.jar`**)**, and **MSCAN Frontend (**`:8848`**)**.

- **Pipeline Execution (BioAgent → Cromwell):** **27 / 29** workflows succeeded on Cromwell—**23 / 23** workflows with bundled `data/input/` examples plus **4 / 6** newly added PR #65/#66 workflows without bundled `data/` directories (`bacterial_mlst_typing`, `bacterial_serotype_typing`, `genomic_functional_annotation`, `metagenomic_functional_annotation`).
- **Data Interoperability (BioAgent ↔ MSCAN):**
  - **Direct Cromwell sync (`website_result_sync`)** reached `imported` for 22 pipelines on 25 December. MSCAN imported the remaining pipeline, `metagenomic_pathogen_identification`, on 28 December (job `dd4fec0c`).
  - **File Delivery & Native File Import (**`website_push`**):** **27 / 27** completed pipelines delivered files cleanly to MSCAN (`file_delivery: delivered`), including native `FuncAssembly` and `FuncReads` imports for both functional-annotation workflows (**24** natively imported pipelines total).
  - **MSCAN → BioAgent Return Path:** `website_search` succeeded (**2 / 2**) and `website_pull` succeeded (**1 / 1**) with an exact byte-for-byte **SHA-256** match (`summary.tsv`, `356 B`).
- **Approval Resume & Web UI:** `evals/smoke_approvals.py` passed **12 / 12** regression tests with **0** live approval-checkpoint errors. MSCAN pages render with **0 SQL error banners** and **0 browser console errors**, clean toolbars, native charts/tables across all populated programs, and a working embedded **MSCAN assistant** drawer.

### Scorecard

| Dimension | Outcome | Notes |
| --- | ---: | --- |
| Non-template pipelines in scope | **29** | Excludes 5 `template_`* workflows (`34` total registered) |
| Cromwell execution succeeded | **27 / 29** | 23/23 bundled-data + 4/6 PR #65/#66 workflows |
| Cromwell failed (missing bundled example data) | **2 / 29** | `metagenomic_strain_phylogenetic_analysis`, `metatranscriptome_growth_rate_Calculation` |
| MSCAN `website_result_sync` | **22 / 23** on 25 December | MSCAN confirmed the final pipeline on 28 December (job `dd4fec0c`). |
| MSCAN `website_push` delivered | **27 / 27** | 100% file delivery across all 27 completed pipelines |
| MSCAN native imports total | **24** | 22 via `website_result_sync` + 2 via `website_push` (`FuncAssembly`, `FuncReads`) |
| MSCAN → BioAgent `website_search` | **2 / 2** | Returned samples and downloadable resources cleanly |
| MSCAN → BioAgent `website_pull` | **1 / 1** | Byte-for-byte SHA-256 verified (`fd508a55...`, `356 B`) |
| BioAgent approval-resume regression | **12 / 12** | `evals/smoke_approvals.py` passed; `0` live checkpoint errors |
| BioAgent ↔ MSCAN Web UI | **Pass** | `0` SQL banners, `0` JS console errors, embedded assistant verified |

---

## Test Environment

- **Code Revisions:** BioAgent `cbc9e99` (`pipeline2agent-v4.0.0` / `main`), MSCAN Backend `8613838` (`mscan_agent_dev`), MSCAN Frontend `0c73a66` (`mscan_agent_dev`), CNCB OAuth `6c46f38` (`develop`, `29/29` unit tests passing).
- **Live Services (bound to** `0.0.0.0`**):**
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
| 23 | `metagenomic_pathogen_identification` | Yes | `meta` | 1126.6s | **Succeeded** | **Imported** (28 Dec, job `dd4fec0c`) | **Delivered** | Five reports and four depth-track archives from the 28 December run |
| 24 | `genomic_functional_annotation` | **No** (PAO1) | `genomic` | 1229.5s | **Succeeded** | `n/a` | **Delivered + Imported** (`FuncAssembly`) | 89 ARG hits + Gene/VF/MGE/SVG tabs · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_genomic_funcflow.png) |
| 25 | `metagenomic_functional_annotation` | **No** (`qc_demo`) | `meta` | 483.6s | **Succeeded** | `n/a` | **Delivered + Imported** (`FuncReads`) | Tabs load cleanly (0 ARG hits on demo reads) · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_meta_funcflow.png) |
| 26 | `bacterial_mlst_typing` | **No** (PAO1) | `genomic` | 222.7s | **Succeeded** | `n/a` | **Delivered** (generic) | `results.zip`, `mlst.raw.tsv`, `mlst.summary.tsv`, `mlst.log` · Native import confirmed on 28 December for the `shortReads` job `88a42aec` |
| 27 | `bacterial_serotype_typing` | **No** (PAO1) | `genomic` | 110.2s | **Succeeded** | `n/a` | **Delivered** (generic) | `results.zip`, `serotype.summary.tsv`, `ectyper.result.tsv`, `ectyper.log` · [Snapshot](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_serotype_generic.png) |
| 28 | `metagenomic_strain_phylogenetic_analysis` | **No** (upstream) | `meta` | 68.7s | **Failed** (`rc=1`) | `n/a` | Not run | Upstream demo produced 122 B empty marker; StrainPhlAn requires multi-sample markers |
| 29 | `metatranscriptome_growth_rate_Calculation` | **No** (PAO1 + CoPTR) | `meta` | 100.0s | **Failed** (`rc=1`) | `n/a` | Not run | `BuildMTRAcDatabase` succeeded (`rc=0`); `MTRAcSampleV2` failed (`rc=1`) on mismatched reads (25 Dec). [Later run succeeded](#growth-rate-runs). |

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

| TCDB Genome (`6` families / substrates / classes) |
| --- |
| [![MSCAN TCDB Genome](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png)](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/mscan_tcdb_genome.png) |

---

## Bidirectional Data Interoperability

| Interoperability Path | Tested | Result | Details |
| --- | --- | --- | --- |
| BioAgent → MSCAN `website_result_sync` | 23 pipelines | **22 imports on 25 December** | MSCAN imported `metagenomic_pathogen_identification` on 28 December (job `dd4fec0c`). |
| BioAgent → MSCAN `website_push` | 27 pipelines | **27 Pass / 0 Fail** | 100% file delivery; `FuncAssembly` & `FuncReads` natively imported. |
| MSCAN → BioAgent `website_search` | 2 samples (`e2e_genomic_pathogen_id`, `e2e_metax_abundance`) | **2 Pass / 0 Fail** | Returned samples and downloadable resources cleanly ([evidence](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json)). |
| MSCAN → BioAgent `website_pull` | 1 discovered file (`summary.tsv`) | **1 Pass / 0 Fail** | Pulled `356 B` into BioAgent workspace with exact **SHA-256** match `fd508a55b23a7ebebbcc326f63a78e7af22637aed5543cf36e416f612a736516`. |
| MSCAN → Embedded BioAgent `observePage` | `retest_meta_read_qc`, `e2e_metax_abundance` | **Pass** | Embedded drawer loads cleanly with live sample context and `0` JS errors. |

---

## Example data coverage

On 25 December, 23 pipelines used bundled examples and six used external inputs. On 29 December, all 29 pipeline directories contained example files. For the six additions, the following comparison uses the SHA-256 values recorded in successful BioAgent jobs.

| Pipeline | Bundled files | Matching successful job |
| --- | ---: | --- |
| `bacterial_mlst_typing` | 1 | `88a42aec` |
| `bacterial_serotype_typing` | 1 | `43a25303` |
| `genomic_functional_annotation` | 1 | `942e31e0` |
| `metagenomic_functional_annotation` | 1 | `b5b7f569` |
| `metagenomic_strain_phylogenetic_analysis` | 5 | `c5873fb5` |
| `metatranscriptome_growth_rate_Calculation` | 2 | Run confirmed by tester. Input match unverified. |

Matching files establish which inputs have run successfully. Automatic selection of the newly bundled examples remains unverified.

---

## Packaged Evidence & Snapshots

All evidence and clean screenshots live under [`docs/test_reports/pipeline_mscan_e2e_2026-12-25/`](pipeline_mscan_e2e_2026-12-25/):

- **Evidence:** [`pipeline_matrix.csv`](pipeline_mscan_e2e_2026-12-25/evidence/pipeline_matrix.csv), [`summary.json`](pipeline_mscan_e2e_2026-12-25/evidence/summary.json), [`run_results.json`](pipeline_mscan_e2e_2026-12-25/evidence/run_results.json), [`interop_roundtrip.json`](pipeline_mscan_e2e_2026-12-25/evidence/interop_roundtrip.json), [`ui_snapshots.json`](pipeline_mscan_e2e_2026-12-25/evidence/ui_snapshots.json), and [`logs/`](pipeline_mscan_e2e_2026-12-25/evidence/logs/).
- **Screenshots:** [`screenshots/agent/`](pipeline_mscan_e2e_2026-12-25/screenshots/agent/) and [`screenshots/mscan/`](pipeline_mscan_e2e_2026-12-25/screenshots/mscan/).
