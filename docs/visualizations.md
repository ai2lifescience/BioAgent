# Interactive Bioinformatics Visualizations

Open **Interactive results** below an assistant answer to explore its output files. Select a tab to switch viewers. Each answer opens one preview at a time, so you can keep chatting without scrolling through a stack of plots. Saved conversations use the same panel when the answer includes its output files.

- Select **Full screen** for a larger view. Press **Esc** to return to the conversation.
- Select **Open in Workspace** to open the selected file in the Workspace preview dialog. The download button saves the original file.
- Switch to **Table** to search and sort the rows behind a chart, or **Source** to inspect a tree, Plotly file, or HTML report.
- Select **Interactive results** again to collapse the panel. The active tab stays selected.

---

## Quick Overview

| # | Visualization | Trigger / Auto-Detection | Where It Renders | Key Interactions |
|---|---|---|---|---|
| 1 | **Live DAG Execution Status Overlay** | `pipeline_job_status` SSE frames on Autograph workflows | Chat approval card (expanded & compact mini-DAG) | Pulsing `running` nodes, green `✓` + elapsed time on `succeeded`, red `✕` on `failed`, click node to highlight edges |
| 2 | **Sandboxed MultiQC / HTML Preview** | `.html`, `.htm` (up to 15 MB) | Chat and Workspace | Sandboxed `<iframe sandbox="allow-scripts" srcDoc>`, `Rendered` / `Source` toggle |
| 3 | **Interactive Table Explorer** | `.tsv`, `.csv` (up to 1,000 parsed rows) | Chat and Workspace | Full-table search, numeric/text column sort, 50-row pagination, inline data bars, risk badges, `Copy TSV` |
| 4 | **Interactive Plotly Charts** | `*.plotly.json` (`{ data, layout }`) | Chat and Workspace | Pan, zoom, hover tooltips, trace toggle, PNG export, auto Light/Dark theme sync |
| 5 | **Taxonomic Sunburst & Cohort Stacked Abundance** | Single-sample profile (`report.tsv`) or multi-sample species matrix (`species_abundance_matrix.tsv`) | Chat and Workspace (`Taxonomy` or `Abundance` / `Table`) | Single-sample: `Sunburst` / `Top-N Bar`, rank selector, Top-N slider. Cohort: stacked composition bars + hover readout |
| 6 | **Interactive Phylogenetic Tree Viewer** | `.nwk`, `.newick`, `.tree`, `.tre` (Newick format) | Chat and Workspace (`Tree` / `Source`) | `Phylogram` / `Cladogram` / `Radial` layouts, zoom controls, isolate search highlight, hover branch length, `Export SVG` |
| 7 | **Variant Lollipop & Segment Coverage Track** | Variant risk report (`final_variant_risk_report.tsv`) or segment depth table (`segments.tsv`) | Chat and Workspace (`Variants` or `Coverage` / `Table`) | Gene/segment selector (defaults to highest-risk gene), non-synonymous filter, z-ordered risk lollipops + detail card; adjustable depth QC threshold slider |

---

## Quick Start Demo (One-Click Self-Contained Test)

On a new chat home screen, click the **`Interactive bio visualizations`** Quick Start card (`QuickStarts.tsx`).

The demo generates eight sample files without uploads. In a saved **Visualization Suite Showcase (All Viewers)** conversation, scroll to the original answer to explore them without rerunning the demo.

| Chat tab | File | Viewer |
|---|---|---|
| PCA | `cohort_pcoa.plotly.json` | Interactive scatter plot |
| Tree | `cohort_phylo.nwk` | Phylogenetic tree |
| Taxonomy | `taxonomy_profile.tsv` | Sunburst and top taxa |
| Abundance | `species_abundance_matrix.tsv` | Stacked composition by sample |
| Variants | `variant_risk_report.tsv` | Variant risk by position |
| Coverage | `segments.tsv` | Segment depth and QC threshold |
| QC report | `qc_summary_report.html` | Sandboxed HTML report |
| AMR | `amr_hits.tsv` | Searchable table |

> **Tip:** To also test **#1 Live DAG Execution Status Overlay**, upload paired-end FASTQ reads and ask BioAgent to plan a multi-step Autograph workflow (e.g., `qc → {kmer, phi}`) via `run_autograph_workflow`.

---

## Detailed Reference & File Schemas

### 1. Live DAG Execution Status Overlay
- **Source:** `frontend/src/features/messages/ApprovalControls.tsx`, `frontend/src/features/messages/ApprovalPreview.tsx`, `frontend/src/features/messages/messages.css`
- **How it works:**
  - During an approved Autograph workflow run, the backend streams `pipeline_job_status` frames carrying `{ workflow_id, step_id, status }`.
  - `ApprovalControls` tracks per-step status (`queued`/`running` → `running`, `succeeded`/`completed` → `succeeded`, `failed`/`error`/`cancelled` → `failed`) and wall-clock start/end timestamps.
  - Both the **compact post-approval mini-DAG** and the **expanded SVG Execution Graph** update in place:
    - `running`: animated `.dag-state-running` pulse ring
    - `succeeded`: green `.dag-state-succeeded` border, `✓` badge, and elapsed duration (e.g. `42s`, `2m`)
    - `failed`: red `.dag-state-failed` border and `✕` badge

### 2. Sandboxed MultiQC / HTML Preview
- **Source:** `frontend/src/features/workspace/FilePreview.tsx`
- **Detection:** Filename ends in `.html` or `.htm`.
- **Security & Size:** Fetches up to **15 MB** (supports full MultiQC reports including bundled JS/CSS assets) and renders inside `<iframe className="preview-html-frame" sandbox="allow-scripts" srcDoc={content} />`—blocking same-origin cookies/DOM access (`allow-same-origin` is intentionally omitted). Includes a `Rendered` / `Source` header switch.

### 3. Interactive Table Explorer
- **Source:** `frontend/src/features/workspace/TableExplorer.tsx`
- **Detection:** Any `.tsv` or `.csv` file (also accessible as the `Table` tab alongside specialized Taxonomy / Variant / Coverage viewers).
- **Features:**
  - Parses up to **1,000 rows** (with pagination at 50 rows/page).
  - Case-insensitive instant search across all columns.
  - Click any column header to sort numerically (when ≥ 70% of values are numeric) or lexicographically.
  - Renders **inline horizontal data bars** for numeric columns whose header matches `abundance|fraction|percent|pct|rpkm|tpm|depth|coverage|identity|score|count|reads|length|pident`.
  - Renders **color-coded risk/status badges** for `High`/`Critical`, `Medium`/`Moderate`, and `Low`/`Pass`/`Ok` cells.
  - One-click **Copy TSV** copies the currently filtered & sorted rows to the clipboard.

### 4. Interactive Plotly Charts (`*.plotly.json`)
- **Source:** `frontend/src/features/messages/PlotlyViewer.tsx`, `frontend/src/features/messages/ArtifactView.tsx`
- **Detection:** Any output file ending in `.plotly.json` containing a valid JSON object with a top-level `"data"` array (and optional `"layout"` object).
- **Example output from `python_execute`:**
  ```python
  import json

  fig = {
      "data": [
          {
              "type": "scatter",
              "mode": "markers",
              "name": "Healthy Control",
              "x": [-0.55, -0.58],
              "y": [0.12, 0.15],
              "text": ["HC_01", "HC_02"],
              "marker": {"size": 10},
          }
      ],
      "layout": {
          "title": "Gut Microbiome Cohort PCA",
          "xaxis": {"title": "PC1 (75.6% variance explained)"},
          "yaxis": {"title": "PC2 (12.7% variance explained)"},
      },
  }
  with open("cohort_pcoa.plotly.json", "w") as f:
      json.dump(fig, f)
  ```
- **Theme Adaptation:** Lazy-loads `plotly.js-dist-min@2.35.2` from jsDelivr on first use and watches `<html data-theme>` via `MutationObserver`, automatically updating transparent backgrounds, ink colors, and gridlines when toggling Light/Dark mode.

### 5. Taxonomic Sunburst & Cohort Stacked Abundance Viewer
- **Source:** `frontend/src/features/messages/TaxonomyViewer.tsx`
- **Auto-Detection (`detectTaxonomyTable`):**
  1. **Single-sample taxonomic profile (`mode: 'profile'`):**
     - Requires a taxon name column (`name`, `taxon`, `clade_name`, `species`, or `taxonomy`), a metric column (`count`, `fraction`, `relative_abundance`, `abundance`, `reads`, or `percentage`), and a rank/ID column (`rank`, `tax_id`, or `clade_name`).
     - Supports switching between **Sunburst** (interactive hover wedges + center metric readout) and **Top-N Bar**, filtering by taxonomic **Rank** (`species`, `genus`, `phylum`, …, `all ranks`), and adjusting **Top-N** (5–25).
  2. **Multi-sample abundance matrix (`mode: 'matrix'`):**
     - Requires first column `sample_id` / `sample` / `id` plus ≥ 4 numeric taxon columns containing microbial taxon names/underscored species.
     - Renders **Cohort Stacked Composition** vertical bars across all samples with a Top-N taxa slider and hover readout showing sample, taxon, and exact relative percentage.

### 6. Interactive Phylogenetic Tree Viewer
- **Source:** `frontend/src/features/messages/PhyloTreeViewer.tsx`, `frontend/src/features/messages/ArtifactView.tsx`
- **Detection:** Any `.nwk`, `.newick`, `.tree`, or `.tre` file. Renders **inline in chat** when produced by `python_execute` or a pipeline, and in Workspace Preview (`Tree` / `Source` tabs).
- **Features:**
  - Pure client-side Newick parser supporting nested clades, quoted labels, internal support values, and branch lengths.
  - Three layouts: **Phylogram** (scaled by branch length), **Cladogram** (aligned tips), and **Radial** (circular layout).
  - Zoom controls (`−`, `+`, `Reset`), real-time **isolate / tip highlight search**, hover readout displaying node label and branch length, and **Export SVG** download.

### 7. Variant Lollipop & Segment Coverage Track Viewer
- **Source:** `frontend/src/features/messages/VariantLollipopViewer.tsx`
- **Auto-Detection (`detectVariantTable`):**
  1. **Variant Lollipop Track (`mode: 'lollipop'`):**
     - Requires a coordinate column (`position`, `pos`, `nt_pos`, `aa_pos`) plus at least one variant annotation column (`amino_acid_variant`, `nucleotide_change`, `variant_effect`, `gene`, `aa_change`, `effect`).
     - Automatically classifies risk from columns matching `/risk|resistance|escape|antigenic/i`, supporting both **text labels** (`High`, `Medium`/`Moderate`, `Low`/`Detected`) and **numeric scores** (`≥ 2` → High, `≥ 1` → Medium) plus antigenic site annotations (`antigen site_*` → Low).
     - Auto-selects the gene/segment with the highest aggregate risk score first, renders higher-risk lollipops on top (z-order), supports a **Non-synonymous only** checkbox, and displays a detailed mutation card on hover or click.
  2. **Segment Coverage Depth Track (`mode: 'coverage'`):**
     - Requires a `segment` column plus `mean_depth` / `depth` (e.g., influenza `segments.tsv`).
     - Renders horizontal depth bars per segment with a live **QC Threshold slider** (default `20×`), dynamically coloring segments passing vs. below threshold and updating the `pass / total` counter.

---

## Architecture & File Map

```text
frontend/src/
├── features/
│   ├── chat/
│   │   └── QuickStarts.tsx                 # Includes "Interactive bio visualizations" starter
│   ├── messages/
│   │   ├── ApprovalControls.tsx            # Tracks live pipeline_job_status per step + timings
│   │   ├── ApprovalPreview.tsx             # Live DAG status classes on expanded & compact SVG DAGs
│   │   ├── ArtifactView.tsx                # Collect outputs attached to this answer
│   │   ├── ChatResults.tsx                 # Tabs, full screen, download and Workspace controls
│   │   ├── PlotlyViewer.tsx                # Lazy CDN Plotly + Light/Dark MutationObserver
│   │   ├── TaxonomyViewer.tsx              # Single-sample Sunburst/Bar + Cohort Stacked Composition
│   │   ├── PhyloTreeViewer.tsx             # Newick parser + Phylogram/Cladogram/Radial SVG + Export
│   │   ├── VariantLollipopViewer.tsx       # Risk Lollipop track + Segment Coverage Depth track
│   │   └── messages.css                    # Live DAG pulse/succeeded/failed animations & badges
│   └── workspace/
│       ├── TableExplorer.tsx               # Search, sort, pagination, inline data bars, risk badges
│       ├── FilePreview.tsx                 # Shared chat and Workspace viewers
│       ├── previewKind.ts                  # File type routing and preview eligibility
│       └── WorkspacePanel.tsx              # Workspace browser and file actions
└── styles.css                              # Shared visualization & dark-mode CSS primitives
tools/
└── capabilities.py                         # Registers "Interactive bio visualizations" Quick Start capability
```
