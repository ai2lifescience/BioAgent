# Pipeline2Agent

Pipeline2Agent is a bioinformatics agent for biological question answering, public
database retrieval, sequence and structure analysis, evidence-backed reporting,
file inspection, and pipeline execution. It exposes deterministic biological operations as typed Agents SDK function tools behind a chat-style web UI, CLI, API, and Python interface.

The Python entry point is `harness.run_agent`; pipeline tools use the
`agent-pipeline` command protocol and configuration uses `AGENT_*` variables.

## Scientific Research Usage Examples

Explore **11 end-to-end bioinformatics research workflows** run live on Pipeline2Agent (data → plan → approval → execution → statistical analysis → interactive visualization) in the full screenshot-guided walkthrough: **[docs/usage_examples.md](docs/usage_examples.md)**.

| # | Example Workflow | Domain & Capabilities | Interactive Viewers & Outputs |
|---|---|---|---|
| 1 | [4-Step Shotgun Metagenomics Surveillance DAG](docs/usage_examples.md#1-4-step-shotgun-metagenomics-surveillance-dag) | Paired-end FASTQ, branching AutoGraph DAG (`qc → {kmer, phi, tcdb}`) | Live DAG overlay, MultiQC HTML, Taxonomic Sunburst, Table Explorer |
| 2 | [Plan-First *De Novo* Assembly & Biosafety Screening](docs/usage_examples.md#2-plan-first-metagenomic-de-novo-assembly--biosafety-screening) | Plan-first dialogue, 4-step DAG (`qc → assembly → {pathogen_id, biosafety}`) | Pre-approval DAG, contig summary, Plotly Length vs. GC% |
| 3 | [Seasonal Influenza A (H3N2) Variant Risk & Coverage](docs/usage_examples.md#3-seasonal-influenza-a-h3n2-variant-risk--segment-coverage) | Clinical viral FASTQ, `pathogen_variant_risk_assessment`, artifact import | Variant Lollipop track, Segment Coverage Depth, Plotly risk bar chart |
| 4 | [48-Sample Longitudinal Antibiotic & Gut Resistome Cohort](docs/usage_examples.md#4-48-sample-longitudinal-antibiotic-perturbation--gut-resistome-cohort) | Linked cohort CSV/TSV, Kruskal-Wallis, FDR, Spearman, PCoA, UPGMA | Cohort Stacked Abundance, Plotly PCoA, Phylogeny, 300-DPI PNG |
| 5 | [StrainPhlAn4 Multi-Sample Strain Phylogenetics](docs/usage_examples.md#5-strainphlan4-multi-sample-metagenomic-strain-phylogenetics) | 5 MetaPhlAn marker profiles, StrainPhlAn4 + RAxML, SNP divergence | Clades Table Explorer, Phylogenetic Tree (Phylogram & Radial), 4-panel Plotly |
| 6 | [*Pseudomonas aeruginosa* PAO1 Multi-System Genome DAG](docs/usage_examples.md#6-pseudomonas-aeruginosa-pao1-multi-system-genome-annotation-dag) | 6.1 MB bacterial genome, parallel 3-branch DAG (`bgc`, `defense`, `secretion`) | Parallel DAG approval & overlay, Table Explorer, 3-panel Plotly inventory |
| 7 | [Metagenomic Bacterial Growth Rate Estimation (CoPTR)](docs/usage_examples.md#7-metagenomic-bacterial-growth-rate-estimation-coptr) | *L. gasseri* reads + reference genome, `metagenomic_growth_rate_Calculation` | CoPTR `log2(PTR)` Table Explorer (`1.1896`), Plotly growth-regime benchmark |
| 8 | [Live NCBI Viral Genome Acquisition, ORFs & IGV Browser](docs/usage_examples.md#8-live-ncbi-viral-genome-acquisition-orfs--igv-genome-browser) | Live NCBI RefSeq `NC_001422.1`, `ncbi_retrieval`, ORF finding, GC scan | Embedded IGV Genome Browser, sliding-window GC% Plotly |
| 9 | [NDM-1 Carbapenemase (PDB `3SPU`) 3D Structure & Loop Flexibility](docs/usage_examples.md#9-ndm-1-carbapenemase-pdb-3spu-3d-structure--loop-flexibility) | Live RCSB PDB `3SPU` (mmCIF), `pdb_download`, `structure_inspect` | Interactive 3Dmol crystal viewer (5 chains, Zn²⁺), Cα B-factor Plotly |
| 10 | [Evidence-Grounded NDM-1 UniProt RAG & PubMed Synthesis](docs/usage_examples.md#10-evidence-grounded-ndm-1-uniprot-rag--pubmed-literature-synthesis) | Live UniProt `C7C422` RAG collection, PubMed search, report synthesis | Workspace Markdown report preview, structured PMID evidence tables |
| 11 | [SARS-CoV-2 Genomic Traceback with Single-Sequence Guard](docs/usage_examples.md#11-sars-cov-2-genomic-traceback-with-single-sequence-guard) | Multi-FASTA `max_records=1` guard, extraction, `traceback_covid19` (Valkyrie + FastTree) | Pre-submission guard, Ranked Genotype Table (`JN.1`), mutation map & phylogeny |

## System Architecture

![The LLM selects actions, the Harness calls tools, and the Intelligent workspace routes files to pipelines and results to viewers.](docs/images/system_architecture_with_results.png)

*Figure 1. The Harness coordinates the LLM and tools, including AutoGraph.
The Intelligent workspace matches files to pipeline inputs and selects
[viewers](docs/visualizations.md) by file type and table schema. The eight
examples illustrate results from a synthetic demo session.*

## What Pipeline2Agent Does

![Pipeline2Agent functions](docs/images/system_functions.png)

*Figure 2. Pipeline2Agent core functions: selecting, configuring, running, and
understanding bioinformatics pipelines, with supporting data, file, and
knowledge operations.*

Pipeline2Agent can:

- answer biology questions and explain biological concepts;
- retrieve records from NCBI, PubMed, UniProt, InterPro, KEGG, QuickGO, PDB,
  and AlphaFold DB;
- analyze nucleotide sequences, genome maps, and protein structures;
- inspect FASTA, CSV, TSV, JSON, Markdown, and text files;
- read and summarize selectable-text PDF documents with page references;
- create evidence-backed reports with sources, citations, and generated files;
- build session-owned web knowledge collections asynchronously and answer from
  retrieved, cited RAG evidence;
- run Shell, Snakemake, Nextflow, and WDL pipelines; and
- retain uploads and generated files within a chat session.



## Quick Start



### 1. Get The Project

```bash
git clone https://github.com/ai2lifescience/BioAgent.git Pipeline2Agent
cd Pipeline2Agent
```



### 2. Create An Environment

```bash
conda create -n openaisdk python=3.11 -y
conda activate openaisdk
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```



### 3. Configure A Model

The harness uses OpenRouter through the OpenAI Python client. Set an API key before running the agent or model-backed reports:

On Linux Bash:

```bash
export OPENROUTER_API_KEY="your-openrouter-api-key"
```

Replace the placeholder with your real key. The variable is available to
Pipeline2Agent commands started from the current terminal session.

Every natural-language request is handled by the Agents SDK; deterministic functions run after the agent selects their registered tools. Offline smoke tests use a scripted model and do not need an API key.

### 4. Start The Web UI

Install Node.js/npm alongside the Python environment, then build the frontend
from the repository root before starting the server:

```bash
conda activate openaisdk
npm --prefix frontend ci
npm --prefix frontend run build
python -B -m interfaces.web --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in a browser. Stop the
server with `Ctrl+C`. Rebuild after frontend changes. The React/TypeScript source
lives in `frontend/`; the server serves its generated `frontend/dist` directory.
Start the Python server from the repository root shown above: runtime paths are
relative to the process working directory, so launching it from `frontend/` or
another directory creates a separate runtime tree.
For Vite development, see the [frontend guide](frontend/README.md).

The command above defaults to `singleuser` without a login. For no-login LAN
access, explicitly set `AGENT_AUTH_MODE=singleuser` and listen on `0.0.0.0`.
For shared deployments, use `AGENT_AUTH_MODE=multiuser` for BioAgent
username/password accounts or configure CNCB SSO with `AGENT_AUTH_MODE=oauth`
or `cas`.
See [startup modes](docs/user_isolation.md#startup-modes) and
[MSCAN setup](docs/mscan_web_bridge.md#first-time-setup).

In local/trusted mode, WDL pipelines use miniwdl by default; isolated mode uses
Cromwell/S3. For [Cromwell execution](docs/web_usage.md#wdl-execution-backend),
[SOCKS proxy configuration](docs/web_usage.md#proxy-and-lan-access), or LAN access,
see the web usage guide.

![Pipeline2Agent new chat screen with conversation history on the left, Quick starts and pipeline filters in the center, and the Workspace file panel on the right.](docs/images/web_ui.png)

*Figure 3. Choose a Quick start or pipeline to fill the message box. You can
edit the request and attach files before sending it.*

### 5. Use Pipeline2Agent

Select a model, enter a request in the message box, and send it. Example
requests:

```text
What is GC content?
```

```text
Analyze PhiX174 segment sequence GAGTTTTATCGCTTCCATGACGCAGAAGTTAACACTTTCGGATATTTCTGATGAGTCGAAAAATTATCTT
```

```text
Search UniProt for BRCA1 human
```

```text
Download PDB structure 1A3N as cif
```

```text
Run template_snakemake with its bundled example data and summarize the results.
```

```text
Run template_nextflow with its bundled example data and summarize the results.
```

```text
Run template_bio with its bundled example data and summarize the results.
```

```text
Run the template_shell example and summarize its assignments and metrics.
```

```text
Search InterPro domains for P0A7V8
```

```text
Find QuickGO annotations for UniProtKB:P0A7V8 taxid 562
```

```text
Get KEGG query: eco:b0002
```

```text
Download AlphaFold structure for P0A7V8 as cif
```

Use the Workspace panel for local input files. Pipeline2Agent stores uploads and outputs
under the active session so later requests in the same chat can reuse them.

Loopback startup defaults to personal use. Running with `--host 0.0.0.0` automatically
enables account login, public registration, and isolated Docker tool workers.
See [User accounts and isolation](docs/user_isolation.md) for the worker image build,
LAN access, supported tools, HTTPS deployment, and existing-conversation migration.

## Architecture

Pipeline2Agent is implemented as a single OpenAI Agents SDK harness. The SDK owns the
agent loop, function-tool dispatch, guardrails, sessions, and tracing. The tools
call deterministic biological libraries and registered external APIs.

```text
User / App
  -> Agent + Runner (OpenAI Agents SDK)
     -> RunConfig.model_provider -> OpenAI Python client -> OpenRouter
     -> Pipeline2Agent function tools
        -> databases, sequence/structure tools, files, evidence, pipelines
     -> SDK sessions (SQLite)
     -> SDK guardrails, tracing, and per-session Unix-local sandbox
  -> structured answer, evidence, status, and workspace files
```

The public entry point is `harness.run_agent`. Each run returns the answer,
SDK session ID, tool evidence, run status, trace events, and workspace file
paths. Uploads and generated files remain in per-session sandboxes.

OpenRouter model IDs are configured in `models/config.py`. A run-scoped SDK
`ModelProvider` resolves these aliases and owns the shared client for root and
specialist agents. Reporting agents live in `tools/agent_tools/`; evidence
indexing and embeddings live in `tools/infrastructure/tool_support/`. See the
[model architecture](docs/architecture.md#models-and-provider-ownership) for
configuration and client lifecycle details.

## Other Interfaces



### CLI

```bash
python -m interfaces.cli "Search UniProt for BRCA1 human"
```



### HTTP API

With the web server running:

```bash
curl -X POST http://127.0.0.1:8000/run \
  -H 'Content-Type: application/json' \
  -d '{"request": "What is GC content?"}'
```

The HTTP request is durable: the `202` response contains a `run_id` and queued
status. Poll `GET /runs/<run_id>` or consume resumable progress from
`GET /runs/<run_id>/events?after=<sequence>`. The browser uses
`POST /run_stream`, which exposes the same queued run as an SSE stream;
`POST /approve_stream` does the same for approval resumes.



### Embedded assistant

Embed the assistant as a drawer in a trusted website with the supplied
`assistant-embed.js` client. To try the integration locally, start the web
server after building the frontend as above, and open the host-page demo:

```bash
python -m interfaces.web --host 127.0.0.1 --port 8000
```

Then open [http://localhost:8000/assistant-demo](http://localhost:8000/assistant-demo)
and ask the embedded assistant about the page's table or chart. A host page can
mount the assistant with a single-use login code and a signed binding ticket.
The SDK observes the rendered page; optional callbacks add structured context:

![Embedded assistant demo](docs/images/assistant_embed_demo.png)

*Embedded assistant drawer connected to the trusted host-page demo.*

```html
<script src="https://agent.example.com/static/assistant-embed.js"></script>
<div id="assistant-root"></div>
<script>
const assistant = AssistantDrawer.mount({
  target: document.getElementById("assistant-root"),
  src: "https://agent.example.com/assistant",
  siteId: "lab-portal",
  getAuthorization: async () => {
    const response = await fetch("/assistant-bootstrap", {method: "POST"});
    if (!response.ok) throw new Error("Website sign-in failed");
    return response.json(); // {code}, obtained by the host backend
  },
  getToken: async () => {
    const response = await fetch("/assistant-token", {method: "POST"});
    if (!response.ok) throw new Error("Assistant connection failed");
    return (await response.json()).token;
  },
  // Optional: adapter: {getPageContext: async () => pageSnapshot()},
});
</script>
```

The two host endpoints call BioAgent's generic backend connector using a private
service credential and the website's authenticated user identity. See the
[web integration guide](docs/web_integration.md) for account linking, page
observation, natural-language push/pull and the complete adapter contract, or
[MSCAN setup](docs/mscan_web_bridge.md) for the reference integration.


### Python

```python
from interfaces.notebook import run_agent

result = run_agent("Analyze PhiX174")
print(result["answer"])
```



## Pipeline Notes

The dependency notes below describe local/trusted execution. Multi-user isolated
execution runs Shell, Snakemake and Nextflow in the worker image and uses the
host-side Cromwell/S3 broker for WDL; dependencies must be available in the
selected execution environment.

- Shell pipelines use the local shell environment.
- Snakemake pipelines require the `snakemake` package included in
`requirements.txt`.
- Nextflow pipelines require a local `nextflow` executable, Java 17 or newer,
  and a POSIX shell. On Windows, run Pipeline2Agent and Nextflow inside WSL.
- WDL pipelines use local `miniwdl` by default and require Docker; see the
  [web usage guide](docs/web_usage.md#wdl-execution-backend) for Cromwell setup.
- Pipeline inputs should be supplied explicitly through the request or uploaded
  through the web UI.
- Use the pipeline catalog to discover the workflows available in this checkout.
  See [pipeline architecture](docs/architecture.md#pipeline-engine) for file
  handling, execution, and adding pipelines.



## Documentation

- [Scientific research usage examples (11 live workflows)](docs/usage_examples.md)
- [Interactive bioinformatics visualizations](docs/visualizations.md)
- [System architecture](docs/architecture.md)
- [Frontend structure and development](frontend/README.md)
- [Web UI usage and examples](docs/web_usage.md)
- [Accounts and isolated execution](docs/user_isolation.md)
- [Generic website integration](docs/web_integration.md)
- [MSCAN web bridge setup and usage](docs/mscan_web_bridge.md)
- [FunctionTool, specialist, and runtime tool definitions](docs/tool_definitions.md)
- [Pipeline manifest definitions](docs/pipeline_definitions.md)
- [Pipeline engine, file handling, and adding pipelines](docs/architecture.md#pipeline-engine)
- [CLI usage and examples](docs/cli_usage.md)
- [Team development workflow](docs/dev_workflow.md)
- [Roadmap and open work](docs/todo.md)
