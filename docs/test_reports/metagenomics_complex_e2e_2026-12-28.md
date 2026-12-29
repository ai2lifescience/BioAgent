# Complex Metagenomic End-to-End Agent Evaluation Report

- **Date:** 2026-12-28
- **Status:** **PASS** (All 5 metagenomic suites passed; all 7 defects discovered during live testing fixed, rebuilt, unit-tested `30/30`, and re-verified live in Chrome)
- **MSCAN Test Project:** `MetaBench_20261228` (`m1_shotgun_dag`, `m2_h1n1_surveillance`, `m3_gut_cohort_resistome`)
- **Live Stack:** CNCB OAuth (`:8090`, bypass enabled), BioAgent (`:8000`, `AGENT_AUTH_MODE=oauth`, Cromwell `v91`, VersityGW S3, rebuilt `bioagent-worker:local`), MSCAN Backend (`:8080/cncb/`, DuckDB proxy-clean), MSCAN Frontend (`:8848`), Google Chrome (`1600×1000`)

---

## 1. Executive Summary

All **5 complex real-world metagenomic workflows (`M1`–`M5`)** passed end-to-end against the live BioAgent + CNCB OAuth + Cromwell + S3 + MSCAN stack, with **0 browser console, page, or HTTP errors** on final verification.

| Task | Classic Metagenomic Scenario | Core Capabilities Verified | Result | Elapsed | Key Verified Outcome |
| --- | --- | --- | --- | ---: | --- |
| **M1** | 4-Stage Shotgun Metagenomics DAG (`qc` → parallel `kmer` + `phi` + `tcdb`) | Autograph DAG planner, typed output handoffs, approval card, Cromwell fan-out, 4× MSCAN `website_result_sync`, Python 2×2 figure, report + `website_push` | **PASS** | `329.6s` DAG + `166.3s` sync/plot | Workflow `98926225...` ran 4 jobs (`21` artifacts, `35` workspace files); all 4 reached `imported` in MSCAN; pushed `m1_shotgun_4stage_summary.png` + report (`b1f0afc0...`) |
| **M2** | Clinical H1N1 Viral Variant Risk & Translational Surveillance | Cromwell `pathogen_variant_risk_assessment`, MSCAN sync, NCBI `NC_026434.1` + **IGV.js**, PDB **`3TI6` 3Dmol**, UniProt RAG (`knowledge_ingest`/`retrieve`), PubMed, report + `website_push` | **PASS** | `54s` pipe + `176.3s` follow-up | All 8 segments covered (`25.02× NA`–`60.97× MP`); synced to MSCAN (`7d4f79c2...`); interactive 3Dmol + IGV.js rendered live; report pushed |
| **M3** | 36-Sample Gut Microbiome Ecology & Resistome Cohort (`HC` vs `IBD` vs `ICU+Abx`) | Multi-table upload, `table_profile`/`table_group`, approved Python (Shannon, Bray-Curtis PCoA, 999-perm PERMANOVA, KW + BH FDR, Spearman), 2×2 300-DPI PNG, report + `website_push` | **PASS** | `297.1s` | PERMANOVA `F=201.97, p=0.001`; Shannon `H=26.26, p=1.99e-6`; ARG `H=31.14, p=1.73e-7`; flagged `ICU_09`; pushed to MSCAN (`c5d2dc77...`) |
| **M4** | MSCAN Native Visualizations & Embedded Assistant Drawer | Live MSCAN **Sample Results**, DuckDB annotator tables, native charts, **Ask assistant** drawer, `observePage`, `Escape` close | **PASS** | Live UI audit | Verified all 4 native tabs on `m1_shotgun_dag` (`QC`, `k-mer`, `PHI`, `TCDB`), H1N1 `Risk Assessment` chart on `m2_h1n1_surveillance`, readable chips, `Escape` close |
| **M5** | Guardrails (`needs_input`) & Multi-Model (`DeepSeek V4 Flash`) `blaKPC-2` | Contract validation (`StrainPhlAn` on raw FASTQ; missing R2), NCBI `NG_049253.1`, ORF/translation, PubMed, reload persistence | **PASS** | `32.0s` + `322.5s` | Refused invalid workflow without guessing; `DeepSeek V4 Flash` computed `GC 61.11%`, `882 bp / 294 aa` ORF (`MSLYRRL...GVNGQ`), 3 cited PubMed studies (`30651402`, `26220969`, `40368038`) |

---

## 2. Verified Metagenomic Workflows & Visual Proof

### 2.1 Task M1 — 4-Stage Autograph Shotgun Metagenomics DAG

- **Workflow ID:** `98926225acc2408f96d18143c09611a0` (`qc` `9656e631...` → parallel `kmer` `f3141cbc...`, `phi` `e8d45856...`, `tcdb` `7f41ee58...`)
- **MSCAN Sync:** All 4 jobs reached **`imported`** in `MetaBench_20261228 / m1_shotgun_dag`; integrated 4-stage summary chart (`m1_shotgun_4stage_summary.png`) and report (`m1_shotgun_integrated_report.md`) delivered via `website_push` (`Receipt: b1f0afc0344649168cf3b8f49547f14a`).

| Expanded 4-Step DAG Approval Card | 4-Step DAG Completed (21 Artifacts) |
| --- | --- |
| ![M1 Expanded Workflow Plan](metagenomics_complex_e2e_2026-12-28/screenshots/m1_dag/m1_02b_workflow_plan_expanded.png) | ![M1 DAG 4 Steps Completed](metagenomics_complex_e2e_2026-12-28/screenshots/m1_dag/m1_03b_dag_4steps_completed.png) |

| Integrated 4-Stage Chart & MSCAN Sync |
| --- |
| ![M1 Integrated Chart and MSCAN Sync](metagenomics_complex_e2e_2026-12-28/screenshots/m1_dag/m1_04_integrated_chart_and_mscan_sync.png) |

### 2.2 Task M2 — Clinical H1N1 Viral Variant Risk & Translational Surveillance

- **Cromwell Job / Workflow:** `20107252b91f40a797969c6417cf9dcf` / `af68e14d-ab3e-42ee-845b-145e87ad9d2f` (`54 s`) · **MSCAN Sync:** `7d4f79c20fde49bd8dc166a002f91407`
- **Multi-Modal Verification:** Covered all 8 segments (`25.02× NA`–`60.97× MP`), rendered **PDB `3TI6`** (H1N1 Neuraminidase + Oseltamivir, 1.69 Å) in **3Dmol** (`Ribbons` + `Sticks`), rendered **NCBI `NC_026434.1`** (`1,850 bp · 17 feature segments`) in **IGV.js**, indexed/queried **UniProt `C3W5S3`** in RAG (`kb_b2b8aa68d85c4323b417439cfe04a199`), gathered PubMed evidence, and pushed `h1n1_surveillance_report.md` to MSCAN.

| Cromwell H1N1 Variant Risk Completed | 3Dmol PDB `3TI6` Neuraminidase (`Ribbons`) |
| --- | --- |
| ![M2 H1N1 Pipeline Done](metagenomics_complex_e2e_2026-12-28/screenshots/m2_viral_surveillance/m2_02_h1n1_variant_risk_done.png) | ![M2 3Dmol 3TI6 Ribbons](metagenomics_complex_e2e_2026-12-28/screenshots/m2_viral_surveillance/m2_04_3dmol_3ti6_neuraminidase.png) |

| 3Dmol `Sticks` + IGV.js `NC_026434.1` Genome Browser |
| --- |
| ![M2 3Dmol Sticks and IGV.js](metagenomics_complex_e2e_2026-12-28/screenshots/m2_viral_surveillance/m2_05_igv_h1n1_genome_browser.png) |

### 2.3 Task M3 — 36-Sample Gut Microbiome Ecology & Resistome Cohort

- **Cohort Data:** [`cohort_metadata.csv`](metagenomics_complex_e2e_2026-12-28/data/cohort_metadata.csv), [`species_abundance_matrix.tsv`](metagenomics_complex_e2e_2026-12-28/data/species_abundance_matrix.tsv), [`resistome_arg_rpkm.tsv`](metagenomics_complex_e2e_2026-12-28/data/resistome_arg_rpkm.tsv)
- **Results:** PERMANOVA `pseudo-F = 201.97, p = 0.001`; Shannon `H = 26.26, p = 1.99 × 10⁻⁶`; Total ARG RPKM `H = 31.14, p = 1.73 × 10⁻⁷`; flagged missing BMI/calprotectin and the extreme `ICU_09` CRKP outlier; pushed `gut_microbiome_resistome_2x2.png` (`854.8 KB`) and `gut_cohort_resistome_report.md` to `MetaBench_20261228 / m3_gut_cohort_resistome` (`Receipt: c5d2dc7784cf449989b86ab60a951f6c`).

| Completed M3 Inline Figure & MSCAN Receipt | Workspace File Preview Modal (`854.8 KB`) |
| --- | --- |
| ![M3 Inline 2x2 Figure](metagenomics_complex_e2e_2026-12-28/screenshots/m3_cohort_ecology/m3_02_completed_inline_figure.png) | ![M3 Workspace Preview Modal](metagenomics_complex_e2e_2026-12-28/screenshots/m3_cohort_ecology/m3_04_workspace_preview_modal.png) |

### 2.4 Task M4 — Live MSCAN Native Visualizations & Embedded Assistant

| M1 — Quality Control (`100,000 → 90,663 → 90,617`) | M1 — k-mer-based Identification (StrobeTaxa) |
| --- | --- |
| ![MSCAN M1 Quality Control](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_03_m1_tab_2_quality_control.png) | ![MSCAN M1 k-mer Identification](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_03_m1_tab_3_k_mer_based_identification.png) |

| M1 — PHI-base Annotation (`5` Phenotypes, DuckDB) | M1 — TCDB Annotation (`3` Families, DuckDB) |
| --- | --- |
| ![MSCAN M1 PHI-base](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_03_m1_tab_4_phi_base_annotation.png) | ![MSCAN M1 TCDB](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_03_m1_tab_5_tcdb_annotation.png) |

| M2 — H1N1 Risk Assessment (`HA 27.44 / NA 25.02`) | Embedded MSCAN Assistant Drawer |
| --- | --- |
| ![MSCAN M2 H1N1 Risk](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_04_m2_h1n1_variant_risk.png) | ![MSCAN Embedded Assistant Drawer](metagenomics_complex_e2e_2026-12-28/screenshots/m4_mscan_interop/m4_05c_embedded_assistant_answered.png) |

### 2.5 Task M5 — Guardrails & Multi-Model (`DeepSeek V4 Flash`)

| M5a — Missing-Prerequisite Guardrail | M5b — `DeepSeek V4 Flash` `blaKPC-2` Analysis |
| --- | --- |
| ![M5a Guardrail](metagenomics_complex_e2e_2026-12-28/screenshots/m5_edge_concurrent/m5_02_guardrail_needs_input.png) | ![M5b DeepSeek Final Answer](metagenomics_complex_e2e_2026-12-28/screenshots/m5_edge_concurrent/m5_05_deepseek_blakpc_final_answer.png) |

---

## 3. Defects Fixed & Live Verification

All **7 defects** discovered during initial testing were resolved, rebuilt (frontend production bundle + `bioagent-worker:local`), unit-tested (**30/30** passing across `smoke_web_contract`, `smoke_session_history`, and `smoke_approvals`), and verified live in Chrome:

| Priority | Fix Implemented | Modified Files | Verified Result |
| --- | --- | --- | --- |
| **P1** | Scoped `bio_safety_input` to ignore `"developer"` runtime continuation JSON and required an actionable enhancement verb for `"immune escape"` while preserving all biosecurity triggers | [`harness/guardrails.py`](../../harness/guardrails.py) | **PASS** — H1N1 `"Immune Escape"` surveillance completed cleanly (`succeeded · 13s`); harmful biosecurity prompts still trigger |
| **P1** | Set single-threaded BLAS env vars (`OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `VECLIB_MAXIMUM_THREADS=1`) in `_safe_environment()`; added `scipy>=1.11.0` to `requirements.txt`, `openaisdk`, and rebuilt `bioagent-worker:local` | [`tools/infrastructure/python_runner.py`](../../tools/infrastructure/python_runner.py), [`requirements.txt`](../../requirements.txt) | **PASS** — First-try isolated `python_execute` printed `OPENBLAS_NUM_THREADS: 1`, `SciPy: 1.17.1`, `Kruskal: statistic 3.8571428571, p-value 0.0495346134` |
| **P2** | Hydrated `elapsed_seconds`, `model_key`, `max_turns`, `evidence`, and `trace` on `pending_approval` in `list_session_messages()` | [`interfaces/api.py`](../../interfaces/api.py) | **PASS** — `Waiting for approval · 4.5s` persisted verbatim across page reload |
| **P2** | Published materialized pipeline artifacts to `uploads/imported/`, excluded them from user attachment chips, and grouped under `outputs` (`imported artifact`) in `WorkspacePanel` | [`isolation/storage.py`](../../isolation/storage.py), [`tools/infrastructure/pipeline_engine/broker.py`](../../tools/infrastructure/pipeline_engine/broker.py), [`ConversationPane.tsx`](../../frontend/src/features/chat/ConversationPane.tsx), [`WorkspacePanel.tsx`](../../frontend/src/features/workspace/WorkspacePanel.tsx) | **PASS** — Materialized `qc_summary.tsv` landed under `uploads/imported/` |
| **P2** | Tracked `pendingApproval` in `AssistantPage.tsx`, locked composer while pending, set status to `Waiting for approval`, and added an inline **Start new chat** banner | [`AssistantPage.tsx`](../../frontend/src/features/assistant/AssistantPage.tsx), [`assistant.css`](../../frontend/src/features/assistant/assistant.css) | **PASS** — Built cleanly in standalone & embedded bundles |
| **P3** | Clarified `Rattus_norvegicus` default preset and `host_fasta` custom-host usage in manifest | [`tools/runtime_tools/pipelines/metagenomic_qc_UniVec_Host/runner.yaml`](../../tools/runtime_tools/pipelines/metagenomic_qc_UniVec_Host/runner.yaml) | **PASS** — Manifest updated |
| **P3** | Widened `.settings select` to `min-width: 150px; max-width: 245px` | [`frontend/src/styles.css`](../../frontend/src/styles.css) | **PASS** — `DeepSeek V4 Flash (Standard)` renders unclipped (`244 px`) |

| Reloaded Pending Approval (`4.5s` Preserved) | First-Try Isolated `scipy 1.17.1` + `OPENBLAS_NUM_THREADS=1` |
| --- | --- |
| ![Post-Fix Pending Approval Reload](metagenomics_complex_e2e_2026-12-28/screenshots/post_fix_verify/fix_02_pending_after_reload_elapsed.png) | ![Post-Fix SciPy and OpenBLAS in Worker](metagenomics_complex_e2e_2026-12-28/screenshots/post_fix_verify/fix_04_scipy_in_worker_verified.png) |

| Unclipped Model Dropdown (`244px`) & Clean Guardrail Completion |
| --- |
| ![Post-Fix Guardrail and Model Dropdown](metagenomics_complex_e2e_2026-12-28/screenshots/post_fix_verify/fix_03_scipy_and_guardrail_passed.png) |

---

## 4. Evidence & Artifact Index

- **Final Evidence JSONs (7):** [`m1_dag_execution.json`](metagenomics_complex_e2e_2026-12-28/evidence/m1_dag_execution.json) · [`m2_session.json`](metagenomics_complex_e2e_2026-12-28/evidence/m2_session.json) · [`m3_session.json`](metagenomics_complex_e2e_2026-12-28/evidence/m3_session.json) · [`m4_mscan_verification.json`](metagenomics_complex_e2e_2026-12-28/evidence/m4_mscan_verification.json) · [`m5a_session.json`](metagenomics_complex_e2e_2026-12-28/evidence/m5a_session.json) · [`m5b_final_session.json`](metagenomics_complex_e2e_2026-12-28/evidence/m5b_final_session.json) · [`post_fix_verify.json`](metagenomics_complex_e2e_2026-12-28/evidence/post_fix_verify.json)
- **Cohort Benchmark Data (3):** [`cohort_metadata.csv`](metagenomics_complex_e2e_2026-12-28/data/cohort_metadata.csv) · [`species_abundance_matrix.tsv`](metagenomics_complex_e2e_2026-12-28/data/species_abundance_matrix.tsv) · [`resistome_arg_rpkm.tsv`](metagenomics_complex_e2e_2026-12-28/data/resistome_arg_rpkm.tsv)
- **Curated Screenshots (19 PNGs):** [`screenshots/`](metagenomics_complex_e2e_2026-12-28/screenshots/)
