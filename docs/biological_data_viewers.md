# Biological data viewers

Pipeline2Agent has built-in viewers for taxonomic profiles, abundance matrices,
phylogenetic trees, variants and coverage. It also integrates IGV.js for genome
annotations and 3Dmol.js for molecular structures.

## Intelligent biological data visualization

Pipeline2Agent chooses a view for each supported result using its file format,
table structure and the metadata returned by the analysis tools. You can
explore different kinds of biological data in the same conversation without
specifying a chart for each file.

The two results below are both TSV files. In the first, each row describes
a taxon in one sample. A sunburst shows how much each taxon contributes.
In the second, each row describes a sample and each column after the sample
ID represents a taxon. Stacked bars make it easy to compare all 48 samples.

| One sample · Taxonomic profile | Multiple samples · Abundance matrix |
| :---: | :---: |
| [![Sunburst and ranked taxa for a single sample](images/usage_examples/t01_05_taxonomy_sunburst.png)](images/usage_examples/t01_05_taxonomy_sunburst.png) | [![Stacked bars comparing relative abundance across 48 samples](images/usage_examples/t04_02_cohort_stacked_abundance.png)](images/usage_examples/t04_02_cohort_stacked_abundance.png) |

## Explore a result

The **Interactive results** panel below an answer shows one file at a time.
If there are several files, use the tabs to switch between them. Select
**Full screen** to enlarge the view and press **Esc** to return. You can
reopen the same panel in a saved conversation.

Choose **Open in Workspace** to inspect the selected file. To view an upload
or another file from the session, select **Preview** in Workspace. Chat and
Workspace share the following five biological views.

| Biological data | Recognized input | What you can explore |
| --- | --- | --- |
| Taxonomic profile | CSV or TSV with a taxon name, a count or fraction, and a rank or identifier | Choose a rank and switch between **Sunburst** and **Top-N Bar** to compare taxa. |
| Abundance matrix | CSV or TSV with samples in rows and taxa in columns | Compare stacked bars across samples. Hover over a segment to see the taxon and its relative abundance. |
| [Phylogenetic tree](images/usage_examples/t05_03_phylo_tree_phylogram.png) | Newick in `.nwk`, `.newick`, `.tree` or `.tre` | Switch between **Phylogram**, **Cladogram** and [**Radial**](images/usage_examples/t05_04_phylo_tree_radial.png). Search for a tip, inspect branch lengths or export an SVG. |
| [Annotated variants](images/usage_examples/t03_02_variant_lollipop.png) | CSV or TSV with positions and variant annotations | Choose a gene or segment, hide changes labeled `synonymous` and select a marker on the lollipop plot to inspect its annotations. |
| [Segment coverage](images/usage_examples/t03_03_segment_coverage.png) | CSV or TSV with segment names and depth values | Compare depth across segments. Move the threshold slider to see how many meet the selected depth. |

Use **Table** to check the rows behind a chart or **Source** to read the
Newick text behind a tree. **Download** saves the original file.

### Genome maps and 3D structures

These two viewers open in separate cards below the answer. The agent's
result identifies the files that belong together. Uploading a sequence or
structure file alone does not create a card.

| Biological data | Result files | What you can explore |
| --- | --- | --- |
| [Genome annotations](images/usage_examples/t08_02_igv_genome_browser.png) | A `genome_map.json` result with annotations and a reference sequence path | Open **Genome browser** to pan and zoom along the reference in IGV.js. The card indicates when it shows only the first 50,000 feature segments. |
| [Molecular structure](images/usage_examples/t09_01_3dmol_ndm1.png) | A structure result in PDB or mmCIF format (`.pdb`, `.cif`, `.mmcif`) | **3D structure** opens automatically in 3Dmol.js. Rotate the model, identify chains by color, toggle ligands when available and switch between **Ribbons**, **Sticks**, **Spheres** and **Lines**. |

## Try the viewers with sample data

In a new chat, select **Interactive bio visualizations** and send the
suggested prompt. It requests eight synthetic files without requiring an
upload. Open `taxonomy_profile.tsv` and `species_abundance_matrix.tsv` to
compare the two views above. Select **Table** in each to see why they differ.

The other six files demonstrate a Newick tree, annotated variants, segment
coverage, a Plotly chart, an HTML report and a searchable table. The
[usage examples](usage_examples.md) also show the genome and structure cards.

## How Pipeline2Agent chooses a viewer

The [agent plans the analysis](architecture.md#biological-data-viewers).
Once the results are available, the browser applies the same rules each
time you open a file. Choosing the viewer requires no additional model call.

- **Result metadata** identifies genome maps and molecular structures for
  dedicated chat cards. A genome map also tells the browser which reference
  sequence belongs with the annotations.
- **File type** determines how the browser reads a preview. For example,
  `.nwk` identifies a Newick tree, while `.tsv` identifies a table whose
  columns need further inspection.
- **Table schema** describes what the rows and columns represent. The browser
  checks the column names and, for an abundance matrix, the values in the
  first data row.

### Schema-aware viewer selection

For example, a file named `abundance.tsv` with columns `name`, `rank` and
`count` opens as a taxonomic profile. The filename can suggest the chat tab
label, but the columns determine the chart. If the file contains only
`sample_id` and `count`, it opens as a searchable table instead.

For CSV and TSV files, the browser requires a header and at least one data
row to select a chart. It ignores case and surrounding spaces in column
names and uses the first matching rule below.

| View | Matching rule |
| --- | --- |
| Taxonomy | One name column (`name`, `taxon`, `clade_name`, `species` or `taxonomy`), one metric (`count`, `fraction`, `relative_abundance`, `abundance`, `reads` or `percentage`) and one of `rank`, `tax_id` or `clade_name`. A single `clade_name` column satisfies both the name and identifier requirements. |
| Abundance | The first column is `sample_id`, `sample` or `id`, followed by at least four columns. At least one of those headers contains an underscore or a [recognized taxon name fragment](../frontend/src/features/messages/TaxonomyViewer.tsx). All but at most one value after the sample ID in the first row must be numeric. |
| Coverage | A `segment` column and either a `depth` column or a header containing `mean_depth`. |
| Variants | One position column (`position`, `pos`, `nt_pos` or `aa_pos`) and one of `variant_effect`, `amino_acid_variant`, `nucleotide_change`, `alt` or `immune_escape_risk`. |
| Table | Any other CSV or TSV. For instance, a table with only `position` and `gene` opens as a table. |

These rules recognize familiar layouts. A table with unfamiliar column names
may open in the table explorer, and a matching header alone cannot establish
the biological meaning of the values. Use **Table** to check the data behind
a chart.

Workspace displays FASTA, BED, GFF, GTF and VCF files as text. For example,
a raw VCF opens as text, while a CSV with `position` and `alt` columns opens
in the variant viewer.

## Other previews and limits

- **[Table explorer](images/usage_examples/t01_06_tcdb_table.png)** searches and
  sorts the preview, with 50 rows per page. Charts and tables use at most
  1,000 complete data rows from the first 400,000 bytes of a CSV or TSV.
  **Copy TSV** copies the header and up to 500 filtered and sorted rows.
  Download the file for the complete dataset.
- **[Plotly charts](images/usage_examples/t04_03_inline_pcoa_plotly.png)** support
  hover, zoom, trace selection and PNG export. A `.plotly.json` file needs
  a top-level `data` array and may include a `layout` object.
- **[HTML reports](images/usage_examples/t01_04_multiqc_report.png)** such as
  MultiQC open in a sandboxed frame. Switch between **Rendered** and **Source**
  to inspect the report and its HTML.

The browser needs the complete file to render a tree, Plotly chart or HTML
report. The limits are 400,000 bytes for Newick, 4 MB for Plotly and 15 MB
for HTML. **Source** shows up to 200,000 characters for Plotly and HTML.

<details>
<summary>Example Plotly file</summary>

Save this example as `measurements.plotly.json` and open it in Workspace.

```json
{
  "data": [
    {"type": "scatter", "mode": "markers", "x": [1, 2, 3], "y": [4, 7, 5]}
  ],
  "layout": {"title": "Sample measurements"}
}
```

</details>

## Viewer implementation

Pipeline2Agent implements the tree, taxonomy, abundance, variant and coverage
views in the web client. [FilePreview](../frontend/src/features/workspace/FilePreview.tsx)
uses [file type rules](../frontend/src/features/workspace/previewKind.ts) and
the table detectors in [TaxonomyViewer](../frontend/src/features/messages/TaxonomyViewer.tsx)
and [VariantLollipopViewer](../frontend/src/features/messages/VariantLollipopViewer.tsx).
[PhyloTreeViewer](../frontend/src/features/messages/PhyloTreeViewer.tsx) parses
Newick and draws the tree as SVG. [TableExplorer](../frontend/src/features/workspace/TableExplorer.tsx)
provides the searchable table behind each CSV or TSV chart.

The client integrates [IGV.js](../frontend/src/features/messages/ArtifactView.tsx)
and [Plotly](../frontend/src/features/messages/PlotlyViewer.tsx) from jsDelivr
and bundles [3Dmol.js](../frontend/src/features/messages/StructureViewer.tsx)
with the frontend. The [system architecture](architecture.md#biological-data-viewers)
explains how the browser associates files with an answer.

### Workflow status

The [execution graph](images/usage_examples/t01_02_dag_live_running.png) in the
AutoGraph approval card shows which steps are running, completed or failed.
[ApprovalControls](../frontend/src/features/messages/ApprovalControls.tsx)
receives `pipeline_job_status` events and [ApprovalPreview](../frontend/src/features/messages/ApprovalPreview.tsx)
updates the graph. The biological data viewers display the files those steps
produce.
