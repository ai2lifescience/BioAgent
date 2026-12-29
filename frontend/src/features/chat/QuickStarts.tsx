import { useMemo, useState } from 'react';
import type { AppConfig, Capability, Pipeline } from '../../types';
import { LineIcon, type LineIconName } from '../../components/icons';

export const fallbackPipelines: Pipeline[] = [
  ['metagenomic_de_novo_assembly', 'Metagenomic de novo assembly'],
  ['metagenomic_pathogen_identification', 'Metagenomic pathogen identification'],
  ['metagenomic_read_quality_control', 'Metagenomic read quality control'],
].map(([name, display_name]) => ({ name, display_name }));

type QuickStartItem = {
  label: string;
  desc: string;
  tag: string;
  icon: LineIconName;
  prompt: string;
};

const quickStarts: QuickStartItem[] = [
  {
    label: 'NCBI genome map',
    desc: 'Fetch RefSeq FASTA, find ORFs & inspect in IGV',
    tag: 'Genomics',
    icon: 'dna',
    prompt: 'Use ncbi_retrieval to download NCBI accession NC_001422.1 as a FASTA file.\nThen use the downloaded FASTA to find ORFs and render an interactive genome map.\nReturn the downloaded path, map path, and reference path.',
  },
  {
    label: 'PDB structure viewer',
    desc: 'Download 1A3N mmCIF & explore chains/ligands in 3Dmol',
    tag: 'Structure',
    icon: 'cube',
    prompt: 'Download PDB structure 1A3N as mmCIF, inspect its chains and ligands, and show the interactive 3D structure viewer.',
  },
  {
    label: 'Metagenomic read quality control',
    desc: 'Filter reads & trim adapters via Cromwell pipeline',
    tag: 'Pipeline',
    icon: 'filter',
    prompt: 'Run the Metagenomic read quality control pipeline (pipeline_name: metagenomic_read_quality_control). Use any parameter values from my request and ask me for missing required values before executing.',
  },
  {
    label: 'Knowledge ingest and retrieve',
    desc: 'Index UniProt docs into a RAG store & query evidence',
    tag: 'RAG',
    icon: 'book',
    prompt: [
      'Build and query a durable knowledge collection using only `knowledge_ingest`, `knowledge_status`, and `knowledge_retrieve`.',
      '### 1. Ingest',
      'Create a new session-owned collection with these parameters:\n- `seed_urls`: ["https://rest.uniprot.org/uniprotkb/P0A7V8.txt"]\n- `allowed_domains`: ["rest.uniprot.org"]\n- `max_pages`: 1\n- `max_depth`: 0',
      'Poll `knowledge_status` until terminal. Report `job_id`, `collection_id`, status, fetched/indexed/chunks, skipped URLs, and errors. Proceed only if status is `succeeded`, indexed > 0, and chunks > 0; otherwise explain the reported failure or empty result and stop.',
      '### 2. Retrieve',
      'Use the returned `collection_id` in this same session. Call `knowledge_retrieve` twice with `top_k=8` and these exact question values:\n1. `FUNCTION`\n2. `InterPro`',
      'This collection contains only P0A7V8, so do not add other words to either query. Do not ingest again or use web/database tools.',
      '### 3. Present the evidence',
      '- Summarize the protein functions.\n- Show a two-column table of InterPro IDs and entry names exactly as recorded.\n- Put identifiers and entry names in inline code to preserve underscores; do not infer family/domain/site classifications.\n- Include source URLs, supporting chunk IDs, brief excerpts, and every `evidence_path`.\n- Explicitly identify anything unsupported by the retrieved evidence.',
    ].join('\n\n'),
  },
  {
    label: 'Plot synthetic data',
    desc: 'Generate a dataset in Python & render a publication PNG',
    tag: 'Analysis',
    icon: 'chart',
    prompt: 'Create and display a polished plot using only synthetic data generated inside the code.\nDo not depend on uploaded files, workspace data, databases, APIs, or internet access.\nGenerate the sample data programmatically, execute the code, save the plot as a PNG in the workspace, verify that it exists, show it directly in the chat, and return the exact path with a brief explanation.',
  },
  {
    label: 'Research and report',
    desc: 'Search PubMed & web sources and synthesize a cited report',
    tag: 'Literature',
    icon: 'sparkles',
    prompt: [
      'Research the reliability of AI agents for scientific research, focusing on citation accuracy, reproducibility, and human oversight. Complete all steps below in this turn.',
      '### 1. Search and collect',
      'Use pubmed_search and web_search to find 6–8 relevant, distinct sources. Prefer primary research and official institutional publications. Record the search date and queries.',
      'Fetch PubMed records/abstracts and relevant web pages using the available tools, including web_fetch. Preserve source identifiers, URLs, publication dates, and actual returned workspace evidence paths.',
      'Distinguish abstracts from full-text sources. Report inaccessible sources and insufficient evidence. Distinguish evaluations of AI agents from studies of standalone language models.',
      '### 2. Retrieve and review',
      'Use evidence_retrieve with the actual returned evidence paths to select supporting excerpts.',
      'Before synthesis, use report_review to assess each source’s:\n- Study type and methods\n- Evaluation setting and sample\n- Main results\n- Uncertainty and limitations',
      'Compare conflicting findings and distinguish empirical evidence from opinion or guidance. Do not invent citations, paths, or numerical results.',
      '### 3. Synthesize and save',
      'Use report_synthesize, then report_write, to save a cited Markdown report containing:',
      '- Title and executive summary\n- Research question and search methods\n- Main findings with citations\n- Evidence comparison table: source, study type, setting/sample, results, and limitations\n- Conflicting evidence and uncertainty\n- Overall limitations and evidence gaps\n- Conclusion\n- References with PMID, DOI, or URL where available\n- Source-to-evidence mapping with exact workspace paths',
      '### 4. Read back and display',
      'After saving, use file_inspection to read the actual report_path returned by report_write.',
      'Display the saved report’s substantive contents directly in this chat, including its title, section headings, main findings with citations, evidence comparison table, uncertainty, limitations, evidence gaps, conclusion, references, and source evidence paths.',
      'Base this display on the saved file. Do not run new searches or regenerate the report after saving. If reading is truncated, read the remaining content when possible; otherwise explicitly disclose what could not be read. If verification fails, report the failure rather than claiming the file was verified.',
      'Use readable Markdown headings, lists, and tables. Show the report once, without raw tool JSON or duplicated summaries.',
      'End with:\n- Exact saved report_path\n- Number of distinct sources reviewed\n- Exact evidence artifact paths',
      'Do not return only a file path or download link.',
    ].join('\n\n'),
  },
  {
    label: 'Interactive bio visualizations',
    desc: 'Prepare demo cohort, taxonomy, tree, variant, coverage & QC HTML data and render every interactive viewer',
    tag: 'Visualizations',
    icon: 'sparkles',
    prompt: [
      'Run a single self-contained `python_execute` script (no uploaded files or internet needed) that synthesizes realistic metagenomic & pathogen demo datasets and writes ALL 8 files below (declare all 8 in `output_paths`) so every built-in interactive viewer can be tested immediately:',
      '1. `cohort_pcoa.plotly.json` — Standard Plotly JSON (`{"data": [...], "layout": {...}}`) for a 2D PCA of 24 synthetic gut metagenomes across 3 clinical groups (`Healthy Control`, `IBD`, `ICU`; 8 samples each) with 3 colored scatter traces (`mode: "markers"`, marker size 10, `text` = sample IDs, PC1/PC2 variance explained in axis titles, title `"Gut Microbiome Cohort PCA"`).',
      '2. `cohort_phylo.nwk` — Valid Newick UPGMA tree (using `scipy.cluster.hierarchy.linkage(method="average")` on pairwise distances of 12 representative samples: `HC_01..HC_04`, `IBD_01..IBD_04`, `ICU_01..ICU_04`) with 4-decimal branch lengths ending in `;`.',
      '3. `taxonomy_profile.tsv` — Single-sample taxonomic profile (`tax_id`, `name`, `rank`, `count`, `fraction`) with realistic bacteria across `species`, `genus`, and `phylum` ranks (≥15 species such as *Lactobacillus crispatus*, *Faecalibacterium prausnitzii*, *Bacteroides uniformis*, *Escherichia coli*, *Klebsiella pneumoniae*, etc.) for the **Taxonomic Sunburst & Top-N Bar** preview.',
      '4. `species_abundance_matrix.tsv` — Multi-sample abundance matrix (`sample_id` followed by 10 underscored gut species columns summing to ~100% per sample across `HC_01..HC_08`, `IBD_01..IBD_08`, `ICU_01..ICU_08`, showing clear dysbiosis shifts) for the **Cohort Stacked Composition** preview.',
      '5. `variant_risk_report.tsv` — Viral variant risk table (`Position`, `Gene`, `Nucleotide_change`, `Amino_acid_variant`, `Variant_effect`, `Receptor_binding_risk_SAalpha2_6`, `Immune_escape_risk`, `Antigenic_site`, `Call_confidence`) across `Gene_HA` (1–1700 bp) and `Gene_NA` (1–1410 bp) with realistic High (`Immune_escape_risk=2`), Medium (`Receptor_binding_risk_SAalpha2_6=1`), Low (`antigen site_Ca/Sb`), and None (`0` / synonymous) mutations for the **Variant Lollipop** preview.',
      '6. `segments.tsv` — 8-segment influenza depth table (`sample`, `segment`, `accession`, `mean_depth`, `depth_status`) for `PB2, PB1, PA, HA, NP, NA, MP, NS` (including one segment near 18× and others 25×–65×) for the **Segment Coverage Depth** preview.',
      '7. `qc_summary_report.html` — Self-contained styled HTML QC summary report (MultiQC-style header, sample QC metric cards, clean HTML table, and a small inline JS filter button) for the **Sandboxed HTML Preview**.',
      '8. `amr_hits.tsv` — Antimicrobial resistance table (`gene`, `drug_class`, `identity`, `coverage`, `depth`, `risk_level`, `reads`) with 15 rows across High/Medium/Low risk classes for the **Interactive Table Explorer** (search, sort, inline data bars, risk badges).',
      'After `python_execute` succeeds, briefly summarize the files and explain that all eight can be explored in the Interactive results tabs below the answer or in Workspace → Preview.',
    ].join('\n\n'),
  },
];

type PipelineCategory = 'All' | 'Metagenomics' | 'Bacterial' | 'Viral' | 'AMR & Risk' | 'Annotation';

function pipelineCategory(entry: Pipeline): Exclude<PipelineCategory, 'All'> {
  const hay = `${entry.name} ${entry.display_name || ''}`.toLowerCase();
  if (/amr|resistance|virulen|risk|pathogen_variant|tracebac/.test(hay)) return 'AMR & Risk';
  if (/viral|virus/.test(hay)) return 'Viral';
  if (/metagenom|metax|kmer|kraken/.test(hay)) return 'Metagenomics';
  if (/annotat|phi_|tcdb|bgc|biosynthetic|defense|secretion|funcflow/.test(hay)) return 'Annotation';
  return 'Bacterial';
}

const CATEGORIES: PipelineCategory[] = ['All', 'Metagenomics', 'Bacterial', 'Viral', 'AMR & Risk', 'Annotation'];

export function QuickStarts({ pipelines, capabilities, onChoose }: { pipelines: Pipeline[]; isolated?: boolean; capabilities?: AppConfig['capabilities']; onChoose: (text: string) => void }) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<PipelineCategory>('All');
  const badge = (state?: Capability) => state && state.status !== 'available'
    ? <small className={`capability-status capability-${state.status}`}>{state.reason}</small>
    : null;
  const pipelinePrompt = (entry: Pipeline) => {
    const label = entry.display_name || entry.name;
    if (entry.name === 'metagenomic_growth_rate_Calculation' || entry.name === 'metatranscriptome_growth_rate_Calculation') {
      const workflow = entry.name.startsWith('metagenomic_') ? 'Metagenome (CoPTR)' : 'Metatranscriptome (mTRAc)';
      return `Run the ${label} pipeline (pipeline_name: ${entry.name}). Growth workflow: ${workflow}. Ask me for reads and a reference by Species, Taxid, or Upload FASTA. For Species or Taxid, show the MSCAN assembly accession and let me select it before planning.`;
    }
    return `Run the ${label} pipeline (pipeline_name: ${entry.name}). Use any parameter values from my request and ask me for missing required values before executing.`;
  };
  const filteredPipelines = useMemo(() => {
    const q = query.trim().toLowerCase();
    return pipelines.filter(entry => {
      const cat = pipelineCategory(entry);
      if (category !== 'All' && cat !== category) return false;
      if (!q) return true;
      return `${entry.name} ${entry.display_name || ''} ${cat}`.toLowerCase().includes(q);
    });
  }, [pipelines, query, category]);

  return <div className="empty-state">
    <div className="empty-intro">
      <span className="empty-kicker">A focused workspace for biology</span>
      <h1>What are you working on?</h1>
      <p>Ask a question, upload data, or run a reproducible pipeline. Results and files stay together in this chat.</p>
    </div>

    <div className="onboarding-card">
      <div className="section-heading">
        <div><span className="eyebrow">Quick starts</span></div>
        <span className="section-count">{pipelines.length} pipelines</span>
      </div>
      <div className="quick-grid">
        {quickStarts.map(item => (
          <button key={item.label} className="quick-card" title={capabilities?.quick_starts[item.label]?.reason} onClick={() => onChoose(item.prompt)}>
            <span className="quick-card-icon" aria-hidden="true"><LineIcon name={item.icon} size={17} /></span>
            <span className="quick-card-body">
              <span className="quick-card-top">
                <strong>{item.label}</strong>
                <span className="quick-card-tag">{item.tag}</span>
              </span>
              <span className="quick-card-desc">{item.desc}</span>
              {badge(capabilities?.quick_starts[item.label])}
            </span>
          </button>
        ))}
      </div>

      <details open className="pipeline-list">
        <summary>
          More pipelines <span>Explore {pipelines.length} reproducible workflows</span>
        </summary>
        <div className="pipeline-controls">
          <div className="pipeline-search">
            <LineIcon name="search" size={14} />
            <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Filter pipelines…" aria-label="Filter pipelines" />
            {query && <button type="button" onClick={() => setQuery('')} aria-label="Clear pipeline filter"><LineIcon name="close" size={13} /></button>}
          </div>
          <div className="pipeline-cats" role="tablist" aria-label="Pipeline categories">
            {CATEGORIES.map(cat => (
              <button key={cat} type="button" role="tab" aria-selected={category === cat} className={category === cat ? 'is-active' : ''} onClick={() => setCategory(cat)}>{cat}</button>
            ))}
          </div>
        </div>
        <div className="pipeline-grid">
          {filteredPipelines.length ? filteredPipelines.map(entry => {
            const cat = pipelineCategory(entry);
            return <button key={entry.name} className="pipeline-card" title={capabilities?.pipelines[entry.name]?.reason} onClick={() => onChoose(pipelinePrompt(entry))}>
              <strong>{entry.display_name || entry.name}</strong>
              <span className="pipeline-card-meta"><span>{cat}</span>{badge(capabilities?.pipelines[entry.name])}</span>
            </button>;
          }) : <div className="pipeline-empty">No pipelines match your filter.</div>}
        </div>
      </details>
    </div>

    <div className="workflow-card">
      <div className="section-heading"><div><span className="eyebrow">Simple workflow</span><span className="section-note">From question to verified result</span></div></div>
      <ol>
        <li><span>1</span><div><strong>Ask</strong><small>Describe the biology task in plain language.</small></div></li>
        <li><span>2</span><div><strong>Work</strong><small>Pipeline2Agent selects tools and inspects your files.</small></div></li>
        <li><span>3</span><div><strong>Review</strong><small>Approve pipelines and download verified outputs.</small></div></li>
      </ol>
    </div>
  </div>;
}
