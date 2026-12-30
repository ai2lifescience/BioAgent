# Pipeline2Agent — Scientific Research Usage Examples

A comprehensive, screenshot-guided collection of **11 end-to-end scientific research workflows** executed live against Pipeline2Agent (`http://127.0.0.1:8000/`) using **`Gemini 4 Neon` (`gemini-4-neon`)** as the default model. Every single example (**11/11 completed with zero console, page, or HTTP errors**) demonstrates the complete research lifecycle:

**Data → Inspection & Plan → Human-in-the-Loop Approval → Execution (Cromwell / Python / Databases / RAG) → Statistical Analysis → Interactive Visualization**

> **Reference datasets:** All tabular demo inputs generated for Task 4 live in [`docs/usage_examples_data/`](usage_examples_data/). Sequence inputs use the bundled repository demo datasets under `tools/runtime_tools/pipelines/*/data/input/`.  
> **Companion guides:** [Biological data viewers](biological_data_viewers.md) · [AutoGraph Design](autograph_design.md) · [Pipeline Definitions](pipeline_definitions.md) · [Database QA](database_qa.md)

---

## Overview Matrix (11 / 11 Completed Live on `Gemini 4 Neon`)

| # | Research Workflow | Core Data & Domain | Key Agent Capabilities & Tools | Primary Interactive Visualizations | Live Session (`gemini-4-neon`) |
|---|---|---|---|---|---|
| 1 | [4-Step Shotgun Metagenomics DAG](#1-4-step-shotgun-metagenomics-surveillance-dag) | Paired-end FASTQ (`qc_demo_R1/R2.fastq.gz`) | `run_autograph_workflow`, Cromwell branching DAG (`qc → {kmer, phi, tcdb}`) | Live DAG status overlay, MultiQC HTML, Taxonomic Sunburst, Table Explorer | ✅ Completed (`f662634f`) |
| 2 | [Plan-First *De Novo* Assembly & Biosafety](#2-plan-first-metagenomic-de-novo-assembly--biosafety-screening) | Single-end shotgun FASTQ (`assembly_demo.fastq.gz`) | Plan-first dialogue, 4-step AutoGraph DAG (`qc → assembly → {pathogen_id, biosafety}`), `python_execute` | Pre-approval DAG, integrated contig table, Plotly Contig Length vs. GC% scatter | ✅ Completed (`01276412`) |
| 3 | [Influenza A (H3N2) Variant Risk & Coverage](#3-seasonal-influenza-a-h3n2-variant-risk--segment-coverage) | Clinical viral FASTQ (`h3n2_small.fastq.gz`) | `pathogen_variant_risk_assessment`, remote artifact import, `python_execute` | Variant Lollipop track, Segment Coverage Depth, Plotly grouped bar chart | ✅ Completed (`247b4827`) |
| 4 | [48-Sample Longitudinal Gut & Resistome Cohort](#4-48-sample-longitudinal-antibiotic-perturbation--gut-resistome-cohort) | 3 linked CSV/TSV tables (`docs/usage_examples_data/`) | `table_profile`, `table_group`, `python_execute` (Kruskal-Wallis, FDR, Spearman, PCoA, UPGMA) | Cohort Stacked Abundance, inline Plotly PCoA, Phylogenetic Tree, 300-DPI PNG | ✅ Completed (`8bc32120`) |
| 5 | [StrainPhlAn4 Multi-Sample Strain Phylogenetics](#5-strainphlan4-multi-sample-metagenomic-strain-phylogenetics) | 5 clinical MetaPhlAn marker files (`*.json.bz2`) | `metagenomic_strain_phylogenetic_analysis` (StrainPhlAn4 + RAxML), archive extraction, `python_execute` | Clades Table Explorer, **Phylogenetic Tree Viewer** (`Phylogram` & `Radial`), 4-panel SNP heatmap Plotly | ✅ Completed (`9edc029e`) |
| 6 | [*P. aeruginosa* PAO1 Multi-System Genome DAG](#6-pseudomonas-aeruginosa-pao1-multi-system-genome-annotation-dag) | 6.1 MB bacterial genome (`bgc_demo_pao1.fasta`) | 3-branch parallel AutoGraph DAG (`bgc`, `defense`, `secretion`), `python_execute` | Parallel DAG approval & live overlay, Table Explorer, 3-panel PAO1 systems Plotly | ✅ Completed (`19c18571`) |
| 7 | [Metagenomic Bacterial Growth Rate (CoPTR)](#7-metagenomic-bacterial-growth-rate-estimation-coptr) | *L. gasseri* reads (`growth_demo.fq.gz`) + reference FNA (`GCF_000014425.1`) | `metagenomic_growth_rate_Calculation` (CoPTR), `python_execute` | CoPTR `log2(PTR)` Table Explorer (`1.1896`), Plotly growth-regime benchmark (`PTR = 2.28×`) | ✅ Completed (`62b89127`) |
| 8 | [NCBI φX174 Genome, ORFs & IGV Browser](#8-live-ncbi-viral-genome-acquisition-orfs--igv-genome-browser) | Live NCBI RefSeq `NC_001422.1` | `ncbi_retrieval`, `sequence_find_orfs`, `genome_render_map`, `python_execute` | Embedded **IGV Genome Browser**, inline Plotly sliding-window GC% | ✅ Completed (`06131e9b`) |
| 9 | [NDM-1 Carbapenemase (3SPU) 3Dmol & B-Factors](#9-ndm-1-carbapenemase-pdb-3spu-3d-structure--loop-flexibility) | Live RCSB PDB `3SPU` (mmCIF) | `pdb_download`, `structure_inspect`, `python_execute` | Interactive **3Dmol** viewer (5 chains, Zn²⁺), Plotly Cα B-factor track | ✅ Completed (`6c907c47`) |
| 10 | [NDM-1 UniProt RAG & PubMed Literature Synthesis](#10-evidence-grounded-ndm-1-uniprot-rag--pubmed-literature-synthesis) | Live UniProt `C7C422` + PubMed corpus | `knowledge_ingest`, `knowledge_retrieve`, `pubmed_search`, `evidence_retrieve`, `report_review`, `report_synthesize`, `report_write`, `file_inspection` | Workspace Markdown report preview, structured PMID evidence tables | ✅ Completed (`11fa0be2`) |
| 11 | [SARS-CoV-2 Genomic Traceback (`traceback_covid19`)](#11-sars-cov-2-genomic-traceback-with-single-sequence-guard) | Multi-FASTA SARS-CoV-2 consensus (`query.fasta`, 5 seqs) | Single-sequence FASTA guard (`max_records=1`), `python_execute`, `traceback_covid19` (MAFFT + Valkyrie + FastTree), remote artifact import | Pre-submission guard, Ranked Genotype Table Explorer, Ranking/Divergence, Mutation Genome Map & Rooted FastTree Phylogeny figures | ✅ Completed (`f95d22ab`) |

---

## Notable Scientific Self-Checks Observed on `Gemini 4 Neon`

Across all 11 live runs, `Gemini 4 Neon` repeatedly verified raw tool outputs instead of blindly trusting assumptions:
- **Structure verification (Task 9):** Caught that RCSB PDB `3SPU` is actually the **apo crystal structure** (5 chains, 10 Zn²⁺ ions, no bound ampicillin) rather than an ampicillin-bound complex as phrased in the prompt.
- **Clinical resistance cross-check (Task 3):** Manually flagged `NA:E119V` (a well-known H3N2 oseltamivir-resistance substitution) for confirmatory review even though the pipeline's `Antiviral_resistance` column returned `NA`.
- **Tool limitation fallback (Task 8):** Detected that `genome_read_features` requires annotated records rather than raw FASTA, transparently switched to `sequence_find_orfs`, and noted the linear FASTA boundary effect on circular phage φX174 genes `A/A*` and `B`.
- **Cross-system genomic insight (Task 6):** Identified that the `Dag` anti-phage defense gene in *P. aeruginosa* PAO1 sits directly inside BGC `cluster_3`, with `Gabija` just 12 genes downstream.
- **Contig & MetaQUAST reconciliation (Task 2):** Reconciled exact FASTA length (`12 contigs`, `13,462 bp`) against MetaQUAST's `12,222 bp` by showing MetaQUAST filters out the 4 contigs under `500 bp` (`1,240 bp`).
- **Strain transmission inference (Task 5):** Distinguished 5 non-clonal strains (`1.456%–2.242%` pairwise marker SNP divergence) from recent clonal transmission (`<0.1%`) and quantified within-host polymorphism (`S353` `0.214%` vs. `N021_1` `0.056%`).
- **Multifork replication physiology (Task 7):** Interpreted *L. gasseri* `log2(PTR) = 1.1896` (`PTR = 2.28× > 2.0`) as active exponential growth with overlapping multifork chromosome replication rounds.
- **Pre-submission input-constraint guard & guided recovery (Task 11):** Caught that `query.fasta` contained **5 sequences** while `traceback_covid19` enforces `min_records: 1, max_records: 1`, blocked Cromwell submission before creating a hanging job, enumerated all 5 sequence IDs with lengths/GC%/N counts, and cleanly extracted `QB150279.1` on follow-up to complete Valkyrie/FastTree genomic traceback.

---

## 1. 4-Step Shotgun Metagenomics Surveillance DAG

**Goal:** Demonstrate a classic paired-end shotgun metagenomics pipeline orchestrated as a **single branching AutoGraph DAG**: quality control and host removal feeding three independent downstream annotation and identification branches concurrently.

- **Session ID:** `f662634f-33a2-466a-bfb7-0056573de225`
- **Workflow ID:** `7b271e3881e24de39413848428e73033`
- **Inputs:**
  - `tools/runtime_tools/pipelines/metagenomic_qc_UniVec_Host/data/input/qc_demo_R1.fastq.gz` (8.5 MB)
  - `tools/runtime_tools/pipelines/metagenomic_qc_UniVec_Host/data/input/qc_demo_R2.fastq.gz` (10.4 MB)
- **DAG Topology:** `qc` (`metagenomic_qc_UniVec_Host`, `host_name=Rattus_norvegicus`) → `{kmer, phi, tcdb}`
  - `kmer`: `metagenomic_pathogen_identification_kmer`
  - `phi`: `phi_annotator_metagenome`
  - `tcdb`: `tcdb_annotator_metagenome`

### Prompt

```text
I uploaded paired-end shotgun metagenomic reads (`qc_demo_R1.fastq.gz` and `qc_demo_R2.fastq.gz`)
from a microbial surveillance study. First inspect the workspace files, then design and request
approval for a 4-step branching AutoGraph workflow (`run_autograph_workflow`): step `qc`
(`metagenomic_qc_UniVec_Host` with `host_name=Rattus_norvegicus`) branching in parallel into three
downstream steps: `kmer` (`metagenomic_pathogen_identification_kmer`), `phi`
(`phi_annotator_metagenome`), and `tcdb` (`tcdb_annotator_metagenome`). Request execution approval
before running.
```

### Walkthrough Screenshots

**Step 1 — Interactive DAG Approval Card:** The agent verifies both uploaded FASTQ files and presents the branching graph (`qc → {kmer, phi, tcdb}`) with mapped inputs and parameters for human approval.

![Task 1 DAG approval](images/usage_examples/t01_01_dag_approval.png)

**Step 2 — Live DAG Execution Status Overlay:** After approval, `qc` transitions to a green checkmark (`✓`) while the downstream branches (`kmer`, `phi`, `tcdb`) update live from `waiting` → `queued` → `running`.

![Task 1 live DAG running](images/usage_examples/t01_02_dag_live_running.png)

**Step 3 — Completed Workflow Card & Outputs:**

![Task 1 completed DAG](images/usage_examples/t01_03_dag_completed.png)

**Step 4 — Sandboxed MultiQC HTML Report (`multiqc_report.html`):** Full 4.6 MB MultiQC v1.25 report rendered safely inside `<iframe sandbox="allow-scripts">` with `Rendered` / `Source` toggle.

![Task 1 MultiQC report](images/usage_examples/t01_04_multiqc_report.png)

**Step 5 — Taxonomic Sunburst Preview (`report.tsv`):** Auto-detected from `kmer` output (828 taxa; dominated by *Lactobacillus crispatus* `37.71%` and *Limosilactobacillus oris* `19.21%`).

![Task 1 taxonomy sunburst](images/usage_examples/t01_05_taxonomy_sunburst.png)

**Step 6 — Interactive Table Explorer (`tcdb_hits.tsv`):** Searchable, sortable 44-column transporter table with one-click `Copy TSV`.

![Task 1 TCDB table explorer](images/usage_examples/t01_06_tcdb_table.png)

---

## 2. Plan-First Metagenomic *De Novo* Assembly & Biosafety Screening

**Goal:** Show **plan-first collaboration**—asking the agent to design a multi-stage workflow before launching any jobs, converting the approved plan into a 4-step branching AutoGraph DAG, and running downstream Python assembly QC + interactive Plotly visualization.

- **Session ID:** `01276412-b1dd-4fa5-aec2-418ab48d19d6`
- **Workflow ID:** `7bc2aa3f`
- **Input:** `tools/runtime_tools/pipelines/metagenomic_de_novo_assembly/data/input/assembly_demo.fastq.gz` (9.0 MB)
- **DAG Topology:** `qc` (`metagenomic_read_quality_control`) → `assembly` (`metagenomic_de_novo_assembly`) → `{pathogen_id (genomic_pathogen_identification), biosafety (risk_screen)}`
- **Key Verified Metrics:**
  - **Assembled contigs:** `12` contigs totaling `13,462 bp` (near-complete ~13.5 kb segmented Influenza A H1N1 genome), `N50 = 1,618 bp` (`L50 = 4`), `N90 = 740 bp` (`L90 = 8`), longest contig `2,218 bp` (`k39_11`, PA), overall `GC = 43.09%`.
  - **MetaQUAST:** `0` misassemblies, duplication ratio `1.022`, `65.12%` reference genome fraction (`12,222 bp` across contigs ≥ 500 bp), read depth `26.5×–316.9×`.
  - **Biosafety (`risk_screen` / ScreenMec):** `12 / 12` contigs flagged (`FLAG`), with the agent appropriately noting that ScreenMec flags regulated-pathogen taxids without distinguishing seasonal vs. high-consequence lineages and recommending `pathogen_variant_risk_assessment` as next step.

### Prompts

**Turn 1 (Plan only — no execution):**
```text
I uploaded clinical single-end shotgun reads (`assembly_demo.fastq.gz`). Please inspect the
workspace file and propose a clear step-by-step analysis plan for read quality control, de novo
assembly, contig-level pathogen identification, and biosafety risk screening. Do NOT launch any
pipeline yet—present the plan first so I can review it.
```

**Turn 2 (Convert approved plan to AutoGraph DAG):**
```text
The plan looks great. Please plan this 4-step branching AutoGraph workflow using
`run_autograph_workflow` on the uploaded `assembly_demo.fastq.gz`: 1) `qc`
(`metagenomic_read_quality_control`) -> 2) `assembly` (`metagenomic_de_novo_assembly`) -> branching
in parallel to 3) `pathogen_id` (`genomic_pathogen_identification`) and 4) `biosafety`
(`risk_screen`). Request execution approval now.
```

**Turn 3 (Downstream Python contig QC & Plotly visualization):**
```text
Inspect all completed assembly, pathogen identification, and biosafety outputs, run
`python_execute` on `final.contigs.renamed.fa` to compute N50, L50, total length, and per-contig
GC%, and save an interactive Plotly scatter chart `contig_length_gc.plotly.json`.
```

### Walkthrough Screenshots

**Step 1 — Plan-First Review (no jobs launched):**

![Task 2 plan first](images/usage_examples/t02_01_plan_first.png)

**Step 2 — 4-Step AutoGraph DAG Approval Card:**

![Task 2 DAG approval](images/usage_examples/t02_02_dag_approval.png)

**Step 3 — Integrated Contig-Level Synthesis (Length, GC%, Depth, Mash Segment, Minimap2 Hit, ScreenMec Flag):**

![Task 2 integrated assembly results](images/usage_examples/t02_03_assembly_results.png)

**Step 4 — Interactive Plotly Contig Length vs. GC% Colored by Read Depth (`contig_length_gc.plotly.json`):**

![Task 2 contig length vs GC Plotly](images/usage_examples/t02_04_contig_plotly.png)

---

## 3. Seasonal Influenza A (H3N2) Variant Risk & Segment Coverage

**Goal:** Run clinical viral variant calling and risk scoring across all 8 Influenza A (H3N2) genome segments, inspect mutations visually on the **Variant Lollipop** and **Segment Coverage Depth** tracks, and synthesize segment-level risk with Python + Plotly.

- **Session ID:** `247b4827-126f-4a4b-80c2-4bfe6992c39e`
- **Input:** `tools/runtime_tools/pipelines/pathogen_variant_risk_assessment/data/input/h3n2_small.fastq.gz` (1.9 MB)
- **Pipeline:** `pathogen_variant_risk_assessment` (`pathogen=H3N2`, `sample_id=Clinical_H3N2_2026`, reference `A/Darwin/2021(H3N2)`)
- **Key Outputs:**
  - `uploads/imported/20be8867801743a1b03ae2658b8ddcf1_final_variant_risk_report.tsv` (`290` total variant calls)
  - `uploads/imported/40ea4760c05941c38ad02c3e8433aca2_segments.tsv` (`8` segments, `3.92×–12.17×`)
  - `outputs/python_exec/2b8a81647292439085cc4dad2ffc0848/h3n2_segment_risk.plotly.json`

### Key Quantitative Findings

- **Antigenic & immune-escape signals:** All `5` flagged entries occur in `Gene_HA`, including two missense variants with positive `Immune_escape_risk`: `HA1:K278N` (`epitope-C`, risk `2`, `standard_confidence`) and `HA2:R32T` (pos `1130`, risk `3`, `low_confidence`).
- **NA resistance cross-check:** `Gene_NA` carried the highest missense count (`18/39`, `46.2%`), including `NA:E119V` (oseltamivir-resistance marker flagged by the agent for manual confirmatory review despite `Antiviral_resistance=NA`).
- **Coverage caveat:** Sequencing depth ranged `3.92×–12.17×` (`0 / 8 ≥ 20×`), with `HA` (`3.99×`), `PB1` (`4.20×`), and `NS` (`3.92×`) below `5×`. `126/290` (`43.4%`) calls were labeled `low_confidence`.

### Walkthrough Screenshots

**Step 1 — Pipeline Approval Card:**

![Task 3 approval](images/usage_examples/t03_01_approval.png)

**Step 2 — Variant Lollipop Track (`Gene_HA` auto-selected):** Red high-risk markers highlight `Immune_escape_risk` calls; clicking a marker opens its annotation card (`HA2:32T G>C · missense · Risk: High`).

![Task 3 variant lollipop](images/usage_examples/t03_02_variant_lollipop.png)

**Step 3 — Segment Coverage Depth Track (`segments.tsv`):** At the default `20×` QC threshold, all 8 segments are highlighted red (`0 / 8 ≥ 20×`), visually alerting the researcher to sequence deeper.

![Task 3 segment coverage](images/usage_examples/t03_03_segment_coverage.png)

**Step 4 — Interactive Plotly Grouped Bar Chart (`h3n2_segment_risk.plotly.json`):**

![Task 3 H3N2 plotly](images/usage_examples/t03_04_h3n2_plotly.png)

---

## 4. 48-Sample Longitudinal Antibiotic Perturbation & Gut Resistome Cohort

**Goal:** Showcase **multi-table ecological & statistical research** in Python — linking clinical metadata, species relative abundances, and ARG RPKM across a longitudinal antibiotic perturbation cohort (`16 subjects × 3 timepoints: Baseline, Day7, Day28`).

- **Session ID:** `8bc32120-5944-4f15-9b3d-e867305c607c`
- **Inputs (bundled in repo):**
  - [`docs/usage_examples_data/longitudinal_metadata.csv`](usage_examples_data/longitudinal_metadata.csv) (`48 rows × 10 cols`)
  - [`docs/usage_examples_data/longitudinal_species_abundance.tsv`](usage_examples_data/longitudinal_species_abundance.tsv) (`48 × 18` gut bacterial species)
  - [`docs/usage_examples_data/longitudinal_arg_rpkm.tsv`](usage_examples_data/longitudinal_arg_rpkm.tsv) (`48 × 14` ARGs)
- **Tools used:** `list_files`, `table_profile`, `table_group`, `python_execute`

### Key Ecological Takeaways Reported by Agent

- **Acute Day 7 dysbiosis:** Antibiotic exposure collapsed *F. prausnitzii* **7.7-fold** (`21.9% → 2.8%`) while driving a **>15-fold** bloom of *E. coli* (`1.6% → 25.1%`) and **>24-fold** bloom of *K. pneumoniae* (`0.8% → 18.6%`), a **10.3-fold** resistome surge (`69.3 → 709.9 RPKM`), and a **9.2-fold** spike in fecal calprotectin (`31.8 → 293.9 µg/g`).
- **Shannon diversity overshoot at Day 28:** Flattened rank-abundance dominance pushed Shannon diversity (`H' = 2.71`) and Simpson (`0.923`) *above* baseline (`2.38` / `0.882`) despite unresolved dysbiosis.
- **Persistent ecological scar:** At Day 28, treated subjects still carried `3.9×` baseline ARG load (`270.3` vs `69.3 RPKM`) and `3.9×` baseline calprotectin (`123.7` vs `31.8 µg/g`).

### Walkthrough Screenshots

**Step 1 — Python Analysis Approval Card (3 staged inputs → 3 declared outputs):**

![Task 4 python approval](images/usage_examples/t04_01_python_approval.png)

**Step 2 — Cohort Stacked Abundance Preview (48 samples × 18 taxa):**

![Task 4 cohort stacked abundance](images/usage_examples/t04_02_cohort_stacked_abundance.png)

**Step 3 — Interactive Bray-Curtis PCoA (`Interactive results` tab):**

![Task 4 inline PCoA Plotly](images/usage_examples/t04_03_inline_pcoa_plotly.png)

**Step 4 — 3-Panel 300-DPI Publication Figure & Highlighted UPGMA Tree (`Day7` highlighted in crimson):**

![Task 4 publication figure](images/usage_examples/t04_05_publication_figure.png)

---

## 5. StrainPhlAn4 Multi-Sample Metagenomic Strain Phylogenetics

**Goal:** Build strain-level maximum-likelihood phylogenies (`RAxML` via **StrainPhlAn4**) directly from 5 clinical MetaPhlAn consensus marker profiles, inspect clade discovery in **Table Explorer**, explore the extracted RAxML Newick tree in the **Interactive Phylogenetic Tree Viewer** (`Phylogram` & `Radial`), and visualize pairwise SNP divergence & intra-host polymorphism in Plotly.

- **Session ID:** `9edc029e-913e-4257-9a39-63563dd76c6d`
- **Inputs:** `tools/runtime_tools/pipelines/metagenomic_strain_phylogenetic_analysis/data/input/{M2.48.ST,M2.58.ST,N021_1,RA023,S353}.json.bz2` (5 files, 80 KB total)
- **Pipeline:** `metagenomic_strain_phylogenetic_analysis` (StrainPhlAn4 / Cromwell)
- **Key Outputs:**
  - `print_clades_only.tsv` (`t__SGB4933` shared across `5 / 5` samples)
  - `outputs/python_exec/d39a03cd15e7432091886fcff9a7759f/strainphlan_clade_tree.nwk` (extracted directly from `RAxML_bestTree.t__SGB4933.StrainPhlAn4.tre`)
  - `outputs/python_exec/d39a03cd15e7432091886fcff9a7759f/strainphlan_clade_summary.plotly.json` (4-panel dashboard)

### Key Strain-Level Findings

- **Clade & markers:** Clade `t__SGB4933` recovered across all `5/5` samples (`61/200` markers passed filtering, `30.5%`, `40.7–47.2 kb` aligned marker sequence).
- **Phylogenetic clustering:** RAxML resolves two sister pairs — `M2.48.ST + M2.58.ST` (closest pair, patristic distance `0.5174`, divergence `1.456%`, `683 / 46,911 SNPs/bp`) and `N021_1 + RA023` (shared internal branch `0.2614`, divergence `1.710%`) — with `S353` basal (`1.733%–2.242%`).
- **Transmission vs. distinct strains:** All 10 pairwise SNP rates fall between `1.456%` and `2.242%`, ruling out recent clonal transmission (`<0.1%`).
- **Intra-sample polymorphism:** `S353` (`0.214%`), `M2.48.ST` (`0.200%`), and `M2.58.ST` (`0.197%`) exhibit elevated within-host microdiversity relative to `RA023` (`0.081%`) and `N021_1` (`0.056%`).

### Walkthrough Screenshots

**Step 1 — StrainPhlAn4 5-Sample Approval Card:**

![Task 5 approval](images/usage_examples/t05_01_approval.png)

**Step 2 — Detected Clades Table (`print_clades_only.tsv`):**

![Task 5 clades table](images/usage_examples/t05_02_clades_table.png)

**Step 3 — Extracted RAxML Newick Tree in Phylogenetic Tree Viewer (`Phylogram` & `Radial`):**

![Task 5 RAxML phylogram](images/usage_examples/t05_03_phylo_tree_phylogram.png)

![Task 5 RAxML radial tree](images/usage_examples/t05_04_phylo_tree_radial.png)

**Step 4 — 4-Panel StrainPhlAn4 Plotly Dashboard (Clades, Marker Filtering, Polymorphism %, Pairwise SNP Rate Heatmap):**

![Task 5 clade summary Plotly](images/usage_examples/t05_05_clade_plotly.png)

---

## 6. *Pseudomonas aeruginosa* PAO1 Multi-System Genome Annotation DAG

**Goal:** Run **three independent bacterial genome annotation suites concurrently** on the complete 6.1 MB *P. aeruginosa* PAO1 reference genome via AutoGraph, then synthesize cross-system colocalization with Python and Plotly.

- **Session ID:** `19c18571-b4a9-422d-a508-2d28aff766ac`
- **Workflow ID:** `8ca8962e`
- **Input:** `tools/runtime_tools/pipelines/bacterial_biosynthetic_gene_clusters/data/input/bgc_demo_pao1.fasta` (6.0 MB)
- **Parallel AutoGraph DAG (`input_type=genome`):**
  - `bgc` (`bacterial_biosynthetic_gene_clusters`)
  - `defense` (`bacterial_defense_system_annotation`)
  - `secretion` (`bacterial_secretion_system_annotation`)

### Key Microbiological Findings

- **Secretion systems (TXSScan):** **22 systems / 136 gene assignments** across 9 types (`3` `T6SSi` clusters, `1` complete `T3SS` 9/9, `3` `T2SS`, `1` `Flagellum`, `1` `Tad` pilus, and shared prepilin peptidase `pilD`).
- **Biosynthetic gene clusters (GECCO):** **9 BGC loci / 165 genes**, dominated by NRP clusters (`170.5 / 235.2 kb`, >72% of BGC sequence), anchored by the 79.4 kb `cluster_6` (pyoverdine-scale NRPS region).
- **Anti-phage defense systems (DefenseFinder):** **6 systems / 10 genes** (`EcoKMcrA`, `RM_Type_I`, `Gabija`, `Rst_HelicaseDUF2290`, `Dag`, `Lugos`).
- **Cross-system colocalization:** The `Dag` defense gene (`C000001_1954`) sits directly inside BGC `cluster_3` (genes 1944–1965), with `Gabija` (genes 1977–1981) just 12 genes downstream.

### Walkthrough Screenshots

**Step 1 — 3-Branch Parallel DAG Approval Card:**

![Task 6 parallel DAG approval](images/usage_examples/t06_01_parallel_dag_approval.png)

**Step 2 — Live Parallel Execution Status Overlay:**

![Task 6 live DAG running](images/usage_examples/t06_02_dag_live_running.png)

**Step 3 — Completed Workflow Card:**

![Task 6 completed DAG](images/usage_examples/t06_03_dag_completed.png)

**Step 4 — Interactive Table Explorer (`systems` output):**

![Task 6 systems table](images/usage_examples/t06_04_systems_table.png)

**Step 5 — Unified PAO1 Chromosomal Systems Inventory Plotly (`pao1_systems_inventory.plotly.json`):**

![Task 6 PAO1 plotly](images/usage_examples/t06_05_pao1_plotly.png)

---

## 7. Metagenomic Bacterial Growth Rate Estimation (CoPTR)

**Goal:** Estimate in situ bacterial chromosome replication rates (`log2(PTR)` and linear Peak-to-Trough Ratio) directly from metagenomic reads paired with a reference genome using **CoPTR** (`metagenomic_growth_rate_Calculation`), then benchmark the observed growth regime in Plotly.

- **Session ID:** `62b89127-d83f-42cf-9160-792a6ef5df46`
- **Inputs:**
  - `tools/runtime_tools/pipelines/metatranscriptome_growth_rate_Calculation/data/input/growth_demo.fq.gz` (*L. gasseri* reads, 9.1 MB)
  - `tools/runtime_tools/pipelines/metatranscriptome_growth_rate_Calculation/data/input/GCF_000014425.1_reference.fna` (*Lactobacillus gasseri* ATCC 33323, 1.9 MB)
- **Pipeline:** `metagenomic_growth_rate_Calculation` (CoPTR / Cromwell)
- **Key Verified Metrics:**
  - **Exact `log2(PTR)`:** `1.1896158172132105` (`coptr_log2ptr.csv`)
  - **Linear Peak-to-Trough Ratio (`PTR = 2 ** log2_PTR`):** **`2.2809×`**
  - **Microbiological Interpretation:** `PTR > 2.0` confirms active fast exponential growth with **overlapping multifork chromosome replication rounds** (>2× coverage near `oriC` relative to `ter`).

### Walkthrough Screenshots

**Step 1 — CoPTR Pipeline Approval Card (`read1` + `assembly_fasta`):**

![Task 7 CoPTR approval](images/usage_examples/t07_01_coptr_approval.png)

**Step 2 — Interactive Table Explorer (`coptr_log2ptr.csv` showing `1.1896` with inline data bar):**

![Task 7 CoPTR table](images/usage_examples/t07_02_coptr_table.png)

**Step 3 — Interactive Plotly Growth-Regime Benchmark (`coptr_growth_profile.plotly.json`):**

![Task 7 CoPTR Plotly](images/usage_examples/t07_03_coptr_plotly.png)

---

## 8. Live NCBI Viral Genome Acquisition, ORFs & IGV Genome Browser

**Goal:** Acquire a live RefSeq viral genome from NCBI (`NC_001422.1`, Enterobacteria phage φX174), discover open reading frames, render an **interactive IGV Genome Browser**, and compute a sliding-window GC% profile in Python + Plotly.

- **Session ID:** `06131e9b-e617-4b3f-9d0b-7b74b229989e`
- **Tools used:** `ncbi_retrieval`, `sequence_find_orfs`, `genome_render_map`, `python_execute`
- **Key Outputs:**
  - `outputs/downloads/ncbi/nucleotide_nc_001422.1-accession_accessions.fasta` (`5,386 bp`)
  - `outputs/sequence_find_orfs/...` (`34` feature segments)
  - `genome_map.json` (rendered inline via IGV.js)
  - `phix174_gc_profile.plotly.json` (`200 bp` window / `50 bp` step, mean GC `44.76%`)

### Walkthrough Screenshots

**Step 1 — Python GC Profile Approval Card:**

![Task 8 python approval](images/usage_examples/t08_01_python_approval.png)

**Step 2 — Embedded IGV Genome Browser + Inline Plotly Sliding-Window GC% Chart:**

![Task 8 IGV genome browser](images/usage_examples/t08_02_igv_genome_browser.png)

---

## 9. NDM-1 Carbapenemase (PDB `3SPU`) 3D Structure & Loop Flexibility

**Goal:** Download and inspect the crystal structure of **New Delhi metallo-beta-lactamase-1 (NDM-1)** directly from RCSB PDB (`3SPU`, X-ray, 2.1 Å), explore chains and catalytic Zn²⁺ ions in the **interactive 3Dmol viewer**, and plot per-residue Cα atomic B-factors highlighting active-site loops `L3` (63–74) and `L10` (210–230).

- **Session ID:** `6c907c47-1c6a-4ec3-8266-08cac4912a0f`
- **Tools used:** `pdb_download`, `structure_inspect`, `python_execute`
- **Key Outputs:**
  - `outputs/structures/3SPU.cif` (`976.5 KB`, 5 chains A–E, 10 Zn²⁺ ions, 9,130 atoms)
  - `outputs/python_exec/6d98ff262dc146c4832f97f763d32f73/ndm1_bfactor_profile.plotly.json`

### Walkthrough Screenshots

**Step 1 — Interactive 3Dmol Molecular Structure Viewer (PDB `3SPU`, 5 chains & catalytic Zn²⁺):**

![Task 9 3Dmol NDM-1 viewer](images/usage_examples/t09_01_3dmol_ndm1.png)

**Step 2 — Interactive Plotly Per-Residue Cα B-Factor Profile (`ndm1_bfactor_profile.plotly.json`):** Shaded `L3` (63–74) and `L10` (210–230) active-site loops with black diamond markers on the six catalytic Zn-coordinating residues.

![Task 9 NDM-1 B-factor Plotly](images/usage_examples/t09_02_bfactor_plotly.png)

> **Scientific correction caught by agent:** `3SPU` is actually the **apo crystal structure** (no bound ampicillin). The agent explicitly flagged this discrepancy rather than hallucinating ligand interactions.

---

## 10. Evidence-Grounded NDM-1 UniProt RAG & PubMed Literature Synthesis

**Goal:** Build a session-owned **durable RAG knowledge base** from curated UniProt protein records (`C7C422`, NDM-1), retrieve primary peer-reviewed literature from **PubMed**, critically review each study's methods and limitations, and write/verify a cited Markdown research report.

- **Session ID:** `11fa0be2-a34e-408a-8aaf-9e30f1c999b5`
- **RAG Collection:** `kb_fd730bad63a241d4b0b5c67a7208ba51` (`1` indexed page, `19` chunks)
- **Tools used:** `knowledge_ingest`, `knowledge_status`, `knowledge_retrieve`, `pubmed_search`, `evidence_retrieve`, `report_review`, `report_synthesize`, `report_write`, `file_inspection`
- **Verified Saved Report:** `outputs/report_write/1a62195ec54e4f6d934efdd276c594a1/NDM-1_Biochemical_Profile_and_Metagenomic_AMR_Surveillance_R.md` (`113` lines, `24,483` bytes)

### Walkthrough Screenshots

**Step 1 — Verified Research Synthesis with Clickable PMIDs:**

![Task 10 RAG and summary](images/usage_examples/t10_01_rag_and_summary.png)

**Step 2 — Evidence Comparison Table & Saved Markdown Report Preview:**

![Task 10 evidence table](images/usage_examples/t10_02_evidence_table.png)

![Task 10 report preview](images/usage_examples/t10_03_report_preview.png)

---

## 11. SARS-CoV-2 Genomic Traceback with Single-Sequence Guard

**Goal:** Demonstrate declarative pipeline input-constraint enforcement (`min_records: 1`, `max_records: 1`) preventing invalid multi-FASTA submission to **`traceback_covid19`**, followed by guided sequence extraction (`python_execute`) and end-to-end SARS-CoV-2 phylogenetic traceback (MAFFT + Valkyrie + FastTree) on Cromwell.

- **Session ID:** `f95d22ab-7abe-4cda-a644-502aaa49b0a2`
- **Input:** `tools/runtime_tools/pipelines/traceback_covid19/data/input/query.fasta` (multi-FASTA with 5 SARS-CoV-2 consensus genomes, 147.8 KB)
- **Pipeline:** `traceback_covid19` (Cromwell Job `ab42e3af2fb347529da62a606523c204`, Remote ID `5c8fdfca-9b6f-4116-852a-ab5d83ce975e`, completed in ~4 min)
- **Key Verified Findings:**
  - **Turn 1 (Single-sequence guard):** Blocked planning before Cromwell, reported `min_records: 1` / `max_records: 1`, and listed all 5 sequences (`QB150279.1`, `QB150277.1`, `QB150275.1`, `QB150274.1`, `QB150266.1`) with lengths (`29,720–29,723 bp`), GC% (`37.82%–37.89%`), and N counts (`0` except `QB150277.1` with `160 N`).
  - **Turn 2 (Extraction & Traceback on `QB150279.1`):** Extracted `QB150279.1` (`SARS-CoV-2/human/USA/WI-WSLH-2601781/2026`, `29,723 bp`) into `QB150279_1.fasta` and completed `traceback_covid19`:
    - **Closest lineage cluster:** **`JN.1`** (all 50 top Valkyrie hits in the JN.1 clade: `JN.1`: 47, `JN.1.39`: 1, `JN.1.45`: 1, `JN.1.9`: 1; scores `0.877237–0.88458`, `35–38` nucleotide differences).
    - **Top match (#1):** `EPI_ISL_19147332` (`V5176466`) — Score `0.88458`, Lineage `JN.1`, 35 total mutation differences (2 subject-private: `22995C/A`, `22896T/A`; 33 query-private), patristic distance `0.2108` subst./site.
  - **Turn 3 (Remote artifact import, mutation profiling & custom visualizations):** Imported `ResultGenotypeRank.tsv`, `mutation_result`, `tree_file`, and `ResultGenotypeRank.tsv.mutlist`, then ran `python_execute` to generate 2 annotated CSV tables (`traceback_summary_top50.csv`, `query_mutations_annotated.csv`) and 3 publication figures:
    - **Phylogenetic placement:** Rooted on `Wuhan-Hu-1`, `QB150279.1` forms a supported sister clade with `V5182169` (`EPI_ISL_19175430`, rank `#6`, SH-like support `0.763`, patristic distance `0.2151`) nested with `V5176466` (`EPI_ISL_19147332`, rank `#1`, support `0.826`).
    - **Mutation profile (154 total variants: 148 SNPs, 6 deletions):** **120 shared JN.1 backbone variants** (including all 6 characteristic in-frame deletions in ORF1a, Spike, and N present in 50/50 top hits) and **34 query-private SNPs**, strongly enriched in **Spike** (`75/154 = 48.7%` total; `15/34 = 44.1%` query-private, including 7 RBD and 5 NTD private SNPs).

### Prompts

```text
Turn 1:
I uploaded SARS-CoV-2 outbreak consensus sequences (`query.fasta`) for genomic traceback analysis.
First check the workspace file path, then plan `traceback_covid19` using `query.fasta` as `query_fasta`
with default Valkyrie/FastTree resources and request execution approval.

Turn 2:
Good catch! Please extract just `QB150279.1` from `query.fasta` into a single-sequence FASTA file
`QB150279_1.fasta` (declare it in `output_paths` with `python_execute`), then plan `traceback_covid19`
using `QB150279_1.fasta` as `query_fasta` with default Valkyrie/FastTree resources and request execution approval.

Turn 3:
import for detailed parsing/visualization
```

### Live Screenshots

**Step 1 — Pre-Submission Single-Sequence Guard (`query.fasta` blocked before Cromwell, all 5 headers listed):**

![Task 11 single-sequence guard](images/usage_examples/t11_01_single_seq_guard.png)

**Step 2 — Completed Turn 3 Detailed Phylogenetic & Mutation Summary (with Pinned Example Sidebar):**

![Task 11 traceback completed](images/usage_examples/t11_02_traceback_completed.png)

**Step 3 — Interactive Table Explorer (`ResultGenotypeRank.tsv` showing ranked `JN.1` traceback hits):**

![Task 11 genotype rank table](images/usage_examples/t11_03_genotype_rank_table.png)

**Step 4 — Top-15 Traceback Match Ranking & Score-vs-Divergence (`traceback_ranking_and_lineages.png`):**

![Task 11 ranking and lineages](images/usage_examples/t11_04_ranking_lineages.png)

**Step 5 — Genome-Wide Mutation Track & Gene/Subregion Distribution (`query_mutation_genome_map.png`):**

![Task 11 mutation genome map](images/usage_examples/t11_05_mutation_genome_map.png)

**Step 6 — Rooted FastTree Phylogeny & Closest-15 Patristic Distance (`traceback_phylogeny.png`):**

![Task 11 traceback phylogeny](images/usage_examples/t11_06_traceback_phylogeny.png)
