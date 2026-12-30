# Pipeline2Agent architecture

This document describes the architecture implemented in this repository. It is the
design reference for the server, the OpenAI Agents SDK integration, public tools,
durable work, knowledge ingestion, pipeline execution, and trusted website
embedding.

The system has four principles:

1. The OpenAI Agents SDK owns agent orchestration, tool calls, streaming events,
   approvals, sessions, and nested agents.
2. Public tools are small, typed SDK FunctionTools. Complex work is composed by
   the agent or by an Agent-as-tool specialist.
3. Long work is durable and observable. A run can continue after the HTTP request
   ends and can be inspected through status or event polling.
4. Host implementation details stay private. Models, browsers, and external
   websites receive workspace-relative paths and structured public results.

## System map

![A researcher guides the Harness, which coordinates the LLM and tools. The Intelligent workspace routes files to pipeline inputs and result viewers. The Biological Data Viewers panel illustrates genomic data, sample comparisons, trees, plots and reports.](images/system_architecture_with_results.png)

*Figure 1. The Intelligent workspace matches files to pipeline inputs and
result viewers. Pipeline2Agent uses the file type, table columns and result
metadata to [select a view](#biological-data-viewers).*

The **Biological Data Viewers** panel illustrates twelve examples of data
and reports that researchers can explore. Pipeline2Agent combines specialized
views with general tools for displaying tables, plots and reports. For
example, a Newick file opens as a phylogenetic tree, an abundance matrix
as stacked bars and a Plotly ordination chart as an interactive scatterplot.
The [viewer guide](biological_data_viewers.md) explains the supported formats
and controls. The [usage examples](usage_examples.md) show actual results.

The diagram below traces requests through the SDK, durable services, and
website integration. Arrows indicate calls or data flow. `<->` indicates a
request and response exchange.

```text
  Web UI / embedded assistant                    CLI / notebook / Python API
              | HTTP                                        | direct calls
              v                                             |
  +-----------------------------------------+               |
  | interfaces/web.py -> interfaces/api.py  |               |
  | /run, /run_stream, /approve_stream      |               |
  +-------------------+---------------------+               |
                      |                                     |
                      v                                     |
  +-----------------------------------------+               |
  | AGENT JOBS: harness/jobs.py             |               |
  | SQLite RunQueue -> detached workers     |               |
  | Run status + sequenced persisted events |               |
  +-------------------+---------------------+               |
                      |                                     |
                      +------------------+------------------+
                                         |
                                         v
  +-----------------------------------------------------------------------------+
  | SHARED SDK RUNTIME: harness/runtime.py                                      |
  | AgentRunContext + RunConfig + SQLiteSession + local SDK sandbox             |
  | Runner.run / Runner.run_streamed -> Pipeline2Agent (SandboxAgent)           |
  | Guardrails, tool execution, nested agents, approval RunState, local traces  |
  |                                                                             |
  | ModelProvider -> models/openrouter_provider.py -> OpenRouter model API      |
  |                  models/local_tools_model.py adapts tool-call transport     |
  +--------------------------------------+--------------------------------------+
                                         |
                                         v
  TOOL SURFACE: tools/registry.py + SDK filesystem capabilities
    |
    +-- FunctionTools: tools/function_tools/
    |     |
    |     +-- biology / data_analysis / sources / workspace / coding
    |     |     -> deterministic operations, provider clients, workspace files
    |     |
    |     +-- knowledge
    |     |     -> KnowledgeService -> repository / indexer
    |     |     -> ingestion queue -> worker -> HTTP or Scrapy crawler
    |     |     -> chunks + embeddings -> knowledge.sqlite3 -> cited retrieval
    |     |
    |     +-- website
    |           -> web_bridge/bridge.py -> authenticated host-page bridge [A]
    |
    +-- Agent.as_tool: tools/agent_tools/
    |     |
    |     +-- specialists: research, pipeline, document, data_analysis,
    |     |                coding, website_guide
    |     |     -> nested SDK Agent -> selected tools
    |     |     -> pipeline_specialist -> pipeline_shell
    |     |           -> agent-pipeline protocol -> pipeline_engine -> verified results
    |     |
    |     +-- reporting: report_review / report_synthesize
    |           -> evidence-bound SDK Agent -> structured review/report draft
    |           -> root or research agent can call report_write to save a file
    |
    +-- SDK Filesystem -> session workspace

  +-----------------------------------------------------------------------------+
  | PRIVATE PERSISTENCE (default locations; host paths stay internal)           |
  | runtime/agent_runs.sqlite3       Agent queue, results, and event log        |
  | runtime/agent_sessions.sqlite3   SDK conversation history                   |
  | runtime/session_metadata/       Session metadata + paused approval state    |
  | runtime/knowledge.sqlite3        Collections, chunks, vectors, ingest jobs  |
  | runtime/website_bridge.sqlite3   Website bindings and correlated calls      |
  | runtime/sessions/<session-id>/   uploads/ inputs/ outputs/                  |
  |                                 runtime/agent_runs/ (pipeline jobs)        |
  +-----------------------------------------------------------------------------+

  EVENT AND RESULT DELIVERY
    SDK events -> harness/streaming.py -> worker -> persisted agent-run events
    Run status / events / results -> HTTP JSON or SSE -> browser
    Tool and API serialization -> public workspace-relative paths

  [A] TRUSTED WEBSITE DATA AND ACTIONS
    Website tools <-> web_bridge/bridge.py <-> assistant iframe <-> trusted host
    Server <-> iframe: HTTP polling; iframe <-> host: checked postMessage
    Host adapter: page context, tables, figures, manual, exports, UI actions
    Explicit website_import_data / website_pull -> uploads/ -> analysis tools
    Linked backend connector <-> durable search/pull/push commands and receipts
```

Agent runs, knowledge ingestion, and pipeline execution have separate job
lifecycles. Specialists execute inside an SDK run and can start or inspect
those jobs through their tools. The website bridge supplies host data and
actions while the embedded assistant retains the full root agent tool set.

The web server, queue, worker, and provider adapters are application
infrastructure. They are not model-facing tools. The model sees the tools
registered by tools/registry.py and the SDK filesystem capabilities.

Other callers use the same runtime boundary. interfaces/api.py provides a
programmatic API and durable enqueue helpers, interfaces/cli.py provides a
command-line session client, and interfaces/notebook.py provides synchronous
and asynchronous notebook helpers. None of these surfaces defines a separate
agent implementation.

## Core architecture responsibilities

| Responsibility | What it provides |
| --- | --- |
| Agent orchestration | One SDK root agent, model turns, tool selection, nested specialists, and final answers |
| Model access | A provider boundary for OpenRouter models, aliases, client lifetime, and tool-call transport adaptation |
| Tool composition | Small typed FunctionTools plus Agent-as-tool specialists that can be combined for multi-step work |
| Session continuity | SDK conversation history, application metadata, resumable approvals, and session-scoped state |
| Workspace isolation | A persistent SDK sandbox with validated workspace-relative paths and host-path redaction |
| [Biological data viewers](#biological-data-viewers) | Browser components that match result files to interactive views using artifact metadata, file types and table columns |
| Durable execution | SQLite-backed queues and detached workers for agent runs, knowledge ingestion, and pipelines |
| Streaming and observability | SDK event normalization, persisted sequence numbers, SSE delivery, polling, traces, and runtime evidence |
| Approval control | Serializable SDK RunState, explicit approval decisions, and approval-aware pipeline operations |
| Knowledge lifecycle | Crawl, normalize, deduplicate, chunk, embed, index, retrieve, and cite trusted knowledge |
| Pipeline execution | Discover, validate, plan, approve, run, monitor, cancel, and verify reproducible workflows |
| Website integration | Authenticated host-page context, structured tables and figures, manuals, imports, and UI actions |
| Public boundary protection | Guardrails, provider isolation, credential protection, structured results, and relative-path serialization |

## Key system functions

These are the main capabilities available through the root agent and its
specialists.

| Capability | Key functions |
| --- | --- |
| Sequence biology | `sequence_stats`, `sequence_find_orfs`, `sequence_translate`, and `sequence_reverse_complement` |
| Genome and structure biology | `genome_read_features`, `genome_render_map`, `structure_inspect`, `blast_search`, `alphafold_download`, and `pdb_download` |
| Biological databases | `ncbi_retrieval`, `database_lookup`, and [database question answering](database_qa.md) for public annotations and archived records |
| Data analysis | `table_profile`, `table_group`, and `table_plot` for workspace CSV, TSV, and Excel data |
| Research and sources | `pubmed_search`, `web_search`, and `web_fetch` for run-local source collection |
| Knowledge base | `knowledge_ingest`, `knowledge_status`, `knowledge_retrieve`, `evidence_index`, and `evidence_retrieve` for durable session-owned knowledge |
| Reports | `report_review`, `report_synthesize`, and `report_write` for evidence-bound review, cited drafting, and saved Markdown reports |
| Workspace and documents | `file_inspection`, `document_read`, `workspace_search`, uploads, downloads, and artifact previews |
| Coding | `code_inspection`, `code_edit`, `code_test`, and approved `python_execute` inside the active workspace |
| Pipelines | `pipeline_shell` operations for catalog, files, examples, plans, runs, status, bounded waits, results, and cancellation |
| Trusted websites | `website_context`, table and figure reads, manual search/read, `website_import_data`, highlights, navigation, and approved host actions |
| User interaction | Persistent sessions, direct or queued runs, streamed events, approval prompts, status polling, and resumable event delivery |

## Repository boundaries

| Area | Responsibility |
| --- | --- |
| harness | SDK runtime context, sessions, streaming, approvals, jobs, sandbox setup, and guardrails |
| models | OpenRouter model provider, model aliases, and wire-format adaptation |
| tools/function_tools | Atomic public SDK FunctionTools grouped by user capability |
| tools/agent_tools | Specialist SDK Agents and Agent-as-tool composition |
| tools/infrastructure | Workspace, providers, knowledge, pipeline engine, tool support, and SDK adapters |
| tools/runtime_tools | Pipeline definitions and domain-specific pipeline bundles |
| interfaces | HTTP API, generated frontend delivery, SSE, workspace API, and delegation to bridge endpoints |
| auth / isolation | Account identity, session ownership, execution policy and disposable worker boundaries |
| web_bridge | Generic identity mapping, browser observation, transfers, embed SDK and website adapters |
| frontend | React/TypeScript assistant/workspace pages, shared API transport and components, and Vite build configuration |
| runtime | Private persistent databases, session files, and job state; separate from generated frontend assets |
| docs | External integration contracts, usage notes, and this architecture reference |
| evals | Smoke checks for boundaries, transport, tools, jobs, website integration, pipelines, and browser contracts |

The top-level legacy composite workflows and the old standalone rag package are not
runtime entry points. New features should extend the current SDK tool,
specialist, knowledge, or pipeline boundaries.

<a id="models-and-provider-ownership"></a>

## OpenAI Agents SDK integration

The SDK is the orchestration boundary. The [Agents SDK tools guide](https://openai.github.io/openai-agents-python/tools/) is the reference for the FunctionTool and Agent-as-tool primitives used here:

- harness/agent.py constructs the root Agent named Pipeline2Agent.
- tools/registry.py supplies the root agent's FunctionTools, specialist
  Agent-as-tools, hosted tools, and runtime tools.
- harness/runtime.py creates one AgentRunContext per run and invokes Runner.run
  for direct work or Runner.run_streamed for queued streaming work.
- the model is selected through the SDK ModelProvider interface in
  models/openrouter_provider.py.
- public function tools use the SDK FunctionTool contract through
  tools/infrastructure/tool_support/decorators.py.
- specialist agents are exposed with Agent.as_tool when a coordinator should
  retain control of the conversation.
- report review and report synthesis are nested SDK Agents. They receive
  evidence paths and source identifiers and do not perform searching or writing.
- `pipeline_specialist` uses the native SDK `pipeline_shell` tool with the
  allowlisted `agent-pipeline` protocol.

The application adds persistence, workspace confinement, provider clients, and
HTTP transport around the SDK. It does not implement a second agent loop.

### Model ownership

models/openrouter_provider.py implements the SDK ModelProvider contract. It
creates one lazy AsyncOpenAI client per run, caches SDK Model objects by native
provider model ID, and closes clients that it owns. models/config.py owns model
aliases, default turn limits, and embedding configuration.

models/local_tools_model.py is a wire adapter for OpenRouter-compatible Chat
Completions responses that contain shell or custom tool calls. It converts those
items to the SDK response-item shape and lets the normal Runner continue the
turn. It is transport compatibility code, not a second orchestration loop.

The current dependency versions are pinned in requirements.txt. The installed
environment currently uses openai-agents 0.22.2 and openai 3.13.0. Update this
document when the supported SDK contract changes.

## Request and run lifecycle

A request is associated with a session identifier and a session-owned workspace.

Direct execution:

1. The HTTP layer validates the request and resolves a session.
2. harness/runtime.py opens the SDK SQLiteSession and the session workspace.
3. AgentRunContext records model, provider, workspace, website binding, and
   execution limits.
4. Runner.run executes Pipeline2Agent with the configured tools and guardrails.
5. The response is converted to the public API shape and persisted in the SDK
   session history.

Durable execution:

1. POST /run or POST /run_stream creates a run in the SQLite RunQueue.
2. The response contains the run identifier and queue status.
3. A detached worker process claims the run and calls the same runtime path.
4. SDK events are normalized by harness/streaming.py and persisted with a
   monotonically increasing sequence number.
5. Clients read status and events using the run endpoints.
6. The run ends as succeeded, failed, interrupted, blocked, or
   pending_approval.

The canonical queue and worker implementation is harness/jobs.py. There are no
separate job_queue.py or job_worker.py runtime services. The module contains the
SQLite queue, claim/update operations, worker entry point, and event persistence.
The default run database is runtime/agent_runs.sqlite3 and
AGENT_RUN_WORKERS defaults to three workers.

A worker failure changes the run to interrupted. The system does not silently
replay an interrupted agent run because tool calls can have side effects. A
caller can create a new run when a retry is appropriate.

### Public run result contract

`harness/contracts.py` defines the versioned JSON envelope shared by direct
callers, the HTTP API, and both browser clients. The current
`result_contract_version` is `1` and includes these distinct collections:

| Field | Meaning |
| --- | --- |
| `workspace_files` | The complete session workspace inventory at the end of the run |
| `artifacts` | Files created or changed by this run, including typed viewer metadata |
| `evidence` | Tool-derived citations, files, and output references that support the answer |

[`tool_support/evidence.py`](../tools/infrastructure/tool_support/evidence.py)
defines the saved source format (`EvidenceRecord` and `EvidenceArtifact`) and
the run summary builder (`EvidenceCollector`). The collector extracts citations,
identifiers, files, and query terms once per record. It keeps the first occurrence
of each piece of evidence while preserving repeated calls in order. Top-level
results appear in `evidence.outputs` and nested calls in `evidence.tool_outputs`.
[`tool_support/artifacts.py`](../tools/infrastructure/tool_support/artifacts.py)
handles workspace file access and validates saved evidence when loading it.

`files` remains a compatibility alias for `workspace_files` while older
integrations migrate. Viewers select from `artifacts` or evidence associated
with the current run, so a persistent file from an earlier answer does not
appear on every later response. New result fields may be added because the
public model permits forward-compatible metadata, but the named fields above
are stable.

The full web client and the embedded assistant use the same
`frontend/src/api.ts` transport for JSON requests, uploads, and SSE frames, with
shared payload types in `frontend/src/types.ts`. Page state stays in `App.tsx`
or `features/assistant/AssistantPage.tsx`; shared request serialization does not
diverge between the two entry points.

### Biological data viewers

The agent uses the LLM to interpret the research question, plan the analysis
and choose tools. Once the tools return files and metadata, the browser
handles [schema-aware viewer selection](biological_data_viewers.md#schema-aware-viewer-selection).
The browser applies deterministic rules without another model call. Chat
and Workspace use the same rules for shared file previews.

The diagram traces three common paths from a result to a viewer.

```text
Research question and available data
    |
    v
Agent plans the analysis and calls tools
    |
    v
Result files and metadata
    |
    +-- Genome map or structure --> Dedicated chat card
    |
    +-- Interactive results ----+
                                |
Workspace preview --------------+--> Shared file preview
                                         |
                                         +-- Newick --> Phylogenetic tree
                                         +-- CSV or TSV
                                                |
                                                +-- Known schema --> Chart
                                                +-- No match --> Table
```

- **Chat and Workspace share file previews.** [ArtifactView](../frontend/src/features/messages/ArtifactView.tsx)
  collects outputs associated with the answer. [ChatResults](../frontend/src/features/messages/ChatResults.tsx)
  opens the selected file in [FilePreview](../frontend/src/features/workspace/FilePreview.tsx),
  the same component that Workspace uses for files in the session.
- **Table detection follows a fixed order.** For CSV and TSV files the
  browser checks for a taxonomic profile, an abundance matrix, segment
  coverage and annotated variants, in that order. If no schema matches,
  the table explorer still lets the researcher search and sort the rows.
- **Genome maps and structures have dedicated chat cards.** Expanding
  **Genome browser** loads the map's reference and annotations into IGV.js.
  The **3D structure** card opens automatically and loads the PDB or mmCIF
  file into 3Dmol.js.

The [biological data viewer guide](biological_data_viewers.md) lists the
supported data types, matching rules, controls and preview limits.

## Streaming, polling, and approvals

The SDK's streamed events are converted into a stable public event vocabulary by
harness/streaming.py. It handles agent lifecycle events, tool calls, tool
results, nested Agent-as-tool events, text deltas, approvals, and errors.

Text deltas are buffered before public path redaction. Function argument deltas
are not exposed as public content. Workers batch event writes so that long
streams do not issue one database transaction for every token. Batches retain
agent, parent call, item, content index, and output-kind metadata and never merge
different scopes. Nested agents with a typed output are marked `structured`;
the browser shows their tool activity without rendering their JSON as narration.
Response completion flushes buffered text even when a provider omits
`response.output_text.done`.

The full chat and compact assistant share a live progress component. It displays
public narration and tool lifecycle events in a muted, expandable activity area,
then renders the returned final answer once. Private reasoning and function
argument deltas are not used as progress text.

Conversation loading rebuilds the same activity/answer layout from the SDK
message history and persisted run events. It pairs final answers with their
session's completed runs, replays the public events through the shared progress
reducer, and folds intermediate narration into the activity section. Older
unscoped text deltas are ignored; saved narration and tool lifecycle events
provide the fallback. A missing event log does not prevent the report loading.

The public event API is sequence based:

- GET /runs/<run-id> returns status and metadata.
- GET /runs/<run-id>/events?after=N returns events after sequence N.
- A client reconnects by retaining the last received sequence and polling again.
- SSE is a delivery format layered over the same persisted events; the run queue
  remains the source of truth.

There is no requirement for a second streaming protocol between the model and
the application. The browser-facing SSE stream and the website postMessage
bridge are separate transports.

Approval flow:

1. A tool or pipeline operation returns an SDK approval request.
2. The run is persisted as pending_approval with serializable RunState.
3. The client receives the approval item through the run event stream.
4. POST /approve or POST /approve_stream records the decision.
5. The worker resumes the saved run state through the SDK.

Code editing and execution do not require an approval gate in the current
configuration. Pipeline execution and cancellation do require SDK approval.

## Sessions and workspace isolation

There are three related stores:

| Store | Default | Purpose |
| --- | --- | --- |
| SDK session history | runtime/agent_sessions.sqlite3 | SDK conversation items and resumable run state |
| application session metadata | runtime/session_metadata | labels, timestamps, website binding metadata, and UI state |
| session workspace | runtime/sessions/<session-id> | files, inputs, outputs, and private pipeline data |

The SDK sandbox is a persistent Unix-local workspace for the session. A
NoopSnapshotSpec is used because the application manages persistence and cleanup.

Workspace directories include:

- uploads for user-provided files, website text exports and backend pulls;
- inputs for staged pipeline example/input files;
- outputs for generated reports and artifacts;
- runtime/agent_runs for pipeline job files and outputs;
- runtime/agent_runs/.pipeline for private pipeline job metadata.

tools/infrastructure/workspace/paths.py is the path boundary. It rejects
absolute paths, traversal, hidden path components, and symlink escapes.
tools/infrastructure/workspace/sdk.py exposes regular files through the SDK
sandbox.

tools/infrastructure/workspace/public.py is the public serialization boundary.
It removes host filesystem prefixes and emits workspace-relative paths in model
messages, browser payloads, tool results, and API responses. A host path may be
used internally by a provider or worker, but it must not cross this boundary.

Files are the source of truth for artifacts. There is no second public artifact
registry that can diverge from the workspace.

## Tool architecture

See [tool definitions](tool_definitions.md) for the model-facing FunctionTool,
Agent-as-tool, website, knowledge, and runtime-tool contracts.

[tools/registry.py](../tools/registry.py) assembles one root tool list under
the deployment's execution policy. The agent can combine [database
lookups](database_qa.md) with reports, table analysis and specialist work
in a single request.

    FUNCTION_TOOLS + specialist Agent-as-tools
                   + hosted tools
                   + runtime tools

The current hosted-tool list is empty. Runtime tools currently include the
pipeline shell adapter.

tools/function_tools/__init__.py is the explicit catalog of public tools. It
does not scan files dynamically and there is no required catalog.py discovery
layer. Each group exports its tools explicitly.

Every public function tool is a native SDK FunctionTool created through the
bio_function_tool decorator. The decorator applies strict input schemas,
timeouts, tool guardrails, and the common FunctionResult envelope. A tool owns
its public input model, deterministic operation, result model, and failure
format.

Public tools should be:

- small enough for an agent to compose;
- deterministic where their work is deterministic;
- explicit about workspace paths and provider side effects;
- safe to call repeatedly when possible;
- independent of other public tools;
- free of direct model prompting or conversation state.

A tool may call an infrastructure service or provider adapter. It should not
call another public model-facing tool to create an implicit workflow.

### Function tool groups

| Group | Current tools |
| --- | --- |
| biology | sequence_stats, sequence_find_orfs, sequence_translate, sequence_reverse_complement, alphafold_download, ncbi_retrieval, database_lookup, pdb_download, blast_search, structure_inspect, genome_read_features, genome_render_map |
| data_analysis | table_profile, table_group, table_plot |
| sources | pubmed_search, web_search, web_fetch |
| knowledge | evidence_index, evidence_retrieve, knowledge_ingest, knowledge_status, knowledge_retrieve |
| workspace | file_inspection, document_read, workspace_search, report_write |
| coding | code_inspection, code_edit, code_test, python_execute |
| website | website_observe, website_connections, website_search, website_pull, website_push, website_transfer_status, website_transfer_retry, website_context, website_read_table, website_read_figure, website_search_manual, website_read_manual, website_import_data, website_list_resources, website_import_resource, website_highlight, website_navigate, website_action |

Data analysis is a capability group rather than a biology subtype. It can profile,
group, and plot tables from any trusted workspace domain.

## Specialist agents

Specialists are SDK Agents used for focused multi-step behavior. They are not
function tools and do not replace atomic tools.

Current specialists:

| Specialist | Responsibility |
| --- | --- |
| research_specialist | web and PubMed research, web fetching, durable knowledge, evidence, report review/synthesis, and report writing |
| pipeline_specialist | pipeline catalog, planning, execution, status, results, and cancellation |
| document_specialist | workspace search, document reading, and file inspection |
| data_analysis_specialist | table profiling, grouping, plotting, file inspection, and workspace search |
| coding_specialist | code inspection, code editing, bounded tests, and approved Python execution |
| website_guide_specialist | trusted website context, tables, figures, manuals, data import, highlights, navigation, actions, and workspace inspection |

The website guide is an Agent-as-tool. It uses the website tools to inspect a
trusted host page and explains the page or guides the user through it. It does
not receive arbitrary browser pixels or private host DOM data.

The specialist files contain instructions and tool composition. Domain
operations belong in FunctionTools or infrastructure services.

## Reporting

tools/agent_tools/reporting contains:

- review.py: an SDK Agent that checks an existing evidence-backed report;
- synthesize.py: an SDK Agent that combines supplied evidence into a draft;
- runtime.py: reporting-specific shared runtime and contracts.

The reporting agents are intentionally bounded. They accept evidence artifacts
and exact source identifiers; they do not search the web, crawl pages, or write
files. report_write is a separate deterministic FunctionTool that writes the
final report artifact to the workspace.

This division keeps retrieval, reasoning, and artifact writing observable and
composable.

## Providers and infrastructure

tools/infrastructure/providers contains integration clients for external data
services. Current families include NCBI Entrez, BLAST, PDB, AlphaFold, and
database adapters for UniProt, InterPro, KEGG, QuickGO, PDB, AlphaFold, MSigDB,
Ensembl-derived positional sets and ClinVar catalogue metadata. The
[provider registry](../tools/infrastructure/providers/database/registry.py)
declares the available operations and filters for `database_lookup`. The service
validates each response against the shared `LookupPage` contract.

Providers are implementation dependencies, not model-facing tools. They:

- validate and normalize provider requests;
- apply timeout, retry, and response-size policies;
- convert provider responses into internal models;
- keep credentials and host networking out of the SDK tool schema.

A public FunctionTool calls a provider when it needs external data and then
returns a stable result model. This preserves SDK-native tool behavior while
keeping vendor-specific code out of agent prompts.

The infrastructure package also contains:

- workspace and public path serialization;
- tool decorators and guardrails;
- the knowledge service and crawler adapters;
- the pipeline engine.

## Knowledge and retrieval

Knowledge is a durable subsystem, separate from ordinary one-shot web search.

The flow is:

    knowledge_ingest
        -> KnowledgeService and KnowledgeRepository
        -> KnowledgeJobQueue and worker
        -> HTTP crawler or optional Scrapy subprocess
        -> normalized KnowledgePage
        -> content hash and chunking
        -> embeddings and SQLite storage
        -> knowledge_retrieve
        -> citation-ready evidence artifact

tools/infrastructure/knowledge owns the service, repository, job queue, worker,
indexer, models, storage, and crawlers. The public FunctionTools are
knowledge_ingest, knowledge_status, knowledge_retrieve, evidence_index, and
evidence_retrieve.

The default database is runtime/knowledge.sqlite3. AGENT_KNOWLEDGE_DB selects a
different path and AGENT_KNOWLEDGE_WORKERS controls the worker count.
AGENT_KNOWLEDGE_CRAWLER accepts auto, http, or scrapy.

The HTTP crawler validates HTTP(S) URLs, rejects private network targets and
credentials, bounds redirects and domains, and limits pages and depth. Scrapy
runs in an isolated subprocess so its reactor does not conflict with the SDK
event loop. Scrapy is optional at runtime but its dependency is included in
requirements.txt.

The current retrieval implementation combines lexical overlap and Python cosine
similarity over stored vectors. It does not require an external vector database
or ANN service. Collection ownership is scoped to the session.

Knowledge ingestion is a durable job. Retrieval is a normal FunctionTool over
completed indexed content. Search results and evidence citations remain
distinct from report synthesis.

## Pipeline engine

<a id="pipeline-runtime"></a>

Pipeline definitions live under tools/runtime_tools/pipelines. The execution
service lives under tools/infrastructure/pipeline_engine and includes commands,
store, service, worker, and engine adapters.

`dependency_graph.py` validates pipeline steps, parameters and input/output
links, checks for cycles, and orders dependencies. `workflow.py` saves the
validated plan and handles scheduling, status, cancellation and recovery.

The pipeline coordinator uses an internal `autograph_specialist` for graph
design. Its typed proposal is defined in
`tools/agent_tools/specialist/pipeline/graph_contracts.py`. The planner has
read-only catalog and file-discovery tools and returns step and input
explanations with its proposed connections. The coordinator opens approval
through `pipeline_shell` after saving a validated plan.
See the [Autograph design](autograph_design.md) for the full planning and
execution flow.

`pipeline_specialist` calls its native SDK `pipeline_shell` tool. The tool
accepts one allowlisted `agent-pipeline` command per call. The parser uses
`shlex` and `argparse` to validate operations and arguments. Each command runs
against the workspace assigned to the session.

The protocol supports:

- catalog, files, and example for discovery;
- plan for a validated, hashed execution plan;
- run for durable execution;
- jobs and status for inspection;
- wait for bounded waiting of at most 30 seconds;
- results for verified outputs and previews;
- cancel for approved cancellation.

Pipeline run and cancellation require approval. Discovery, planning, status,
bounded wait, and result inspection do not.

Pipeline metadata is stored in runtime/agent_runs/.pipeline/jobs.sqlite3 within
the session workspace. Job files and outputs are stored under
runtime/agent_runs/<job-id>/. Job states are planned, queued, running, succeeded, failed,
timed_out, cancelled, and interrupted.

The plan hashes the pipeline definition and input files. The worker verifies
those hashes, copies inputs into the job directory, checks output confinement,
and records output hashes. Results can include ZIP artifacts, table previews,
and metrics.

### Adding a pipeline

Add a self-contained bundle under tools/runtime_tools/pipelines with a
runner.yaml manifest, declared inputs and outputs, an engine configuration,
example data when useful, and a README. Keep execution-specific code inside
the bundle. The pipeline engine discovers bundles from this directory, validates
the manifest, and exposes the bundle through catalog, plan, run, status, and
results operations. See [pipeline manifest definitions](pipeline_definitions.md)
for the field contract and selection guidance. Add or update a pipeline smoke
check when the bundle changes.

Supported adapters include shell, Snakemake, Nextflow, and WDL. WDL execution
uses local miniwdl by default; setting `CROMWELL_URL` selects the Cromwell REST
backend. A manifest can declare a container boundary for deployment metadata,
but local execution does not automatically containerize every engine. Local
process limits include per-process memory limits; aggregate cgroup isolation is
a deployment concern.

The local and isolated executors share `service.prepare_execution()` and the
engine adapters. In the isolated multi-user profile, the specialist's
`pipeline_shell` tool calls `tools/infrastructure/pipeline_engine/broker.py`.
Shell, Snakemake and Nextflow execute through `service.execute_engine()` in Docker.
WDL uses the same `engine/cromwell.py` preparation and REST client as the ordinary
executor, with a bounded, credential-bearing transport supplied by the broker.
The broker owns private snapshots, ownership checks, quotas, persisted remote IDs,
restart reconciliation, and workflow-scoped S3 artifact registration. It does not
generate WDL submissions independently. Workflow policy remains separate from
engine compatibility. See [current limits and validation](user_isolation.md).

## User ownership

Authentication and execution isolation are reusable root packages: `auth/` and
`isolation/`. Auth has no dependency on Docker or the agent runtime. Isolation
accepts an explicit `WorkspaceAccess` with the ownership store and workspace root;
`harness.sandbox.execution_access()` wires those application dependencies. The
container supervisor and remote pipeline reconciler have separate lifecycles,
started and stopped by the web server.

`auth/` defines trusted principals, local/password authentication,
and an immutable session ownership registry. HTTP authentication in
`interfaces/auth.py` establishes a context-local principal; application services
check ownership before accessing session resources. Jobs persist their owner
and reconstruct execution identity in detached workers. The frontend wraps all
three page entries in `AuthGate` for registration, login, logout, and account-state changes.
See [User accounts and isolation](user_isolation.md) for configuration and
migration. `isolation/supervisor.py` supervises Docker tool workers in multi-user mode;
`isolation/worker.py` runs the registered operation with selected inputs in a
private disk-backed staging directory. JSON carries control messages, not file
bodies. The server retains credentials and account/queue databases. Containers
mount only their disposable staging directories, have no direct network, and
return bounded JSON. The supervisor validates and streams changed files into
the owned workspace after the container stops. Storage quotas and reservations
are separate from memory and preview budgets. Model-facing
tools that lack this boundary are excluded from the isolated profile.

[`isolation/network.py`](../isolation/network.py) handles public HTTP for web,
literature, structure and database tools. The worker calls `network.install()`
to send requests over its bounded JSON pipe. The supervisor calls
`network.fetch()` on the host to validate each destination and connect to the
approved IP. Each redirect goes through the same checks. Database endpoint and
method permissions live in [`isolation/provider_policy.py`](../isolation/provider_policy.py).

## Trusted website embedding

The bridge implementation is owned by the root `web_bridge/` package. Its core
calls `ports.HostServices`; `adapters/bioagent.py` supplies the application's
account, session and storage services. Agent-facing website tools belong to
`tools/function_tools/website/`, with the specialist in
`tools/agent_tools/specialist/website_guide.py`. They call the SDK-independent
bridge services. The web server and runtime keep small integration hooks. See [module organization](../web_bridge/README.md).

The website bridge links accounts, observes the rendered host page, and exchanges
data/results through backend connectors. Structured page callbacks enrich DOM
observation; backend transfers also work from standalone chats without an open tab.
The full external developer contract is in
[docs/web_integration.md](web_integration.md).

The bridge package provides:

- per-site service credentials, signing keys and exact origins through
  AGENT_WEBSITE_CLIENTS_FILE or AGENT_WEBSITE_CLIENTS;
- optional AGENT_WEBSITE_SITES origin overrides and AGENT_WEBSITE_SECRET fallback;
- external identity mapping, single-use login codes and binding tickets;
- session, site, and instance-scoped bindings;
- SQLite browser requests/responses, transfer commands and delivery records;
- an eight-hour binding lifetime;
- request timeout and context/result size limits.

The bridge uses postMessage between the host page and the embedded assistant and
HTTP polling between the assistant server and the host bridge. It is separate
from agent SSE.

The canonical local fixture is the React page in
`web_bridge/frontend/demo/AssistantDemoPage.tsx`, served at `/assistant-demo`.
The iframe UI lives in `frontend/src/features/assistant/AssistantPage.tsx` and is
served at `/assistant`. External websites load the standalone public client from
`/static/assistant-embed.js`, sourced from
`web_bridge/frontend/embed.ts` (built to `frontend/dist/static/assistant-embed.js`). The old examples/external-workspace
page is not the runtime fixture.

The host can implement these callbacks:

- getPageContext;
- readTable;
- readFigure;
- searchManual;
- readManual;
- exportData;
- highlight;
- navigate;
- invokeAction.

The SDK supplies rendered DOM observation and route-change detection without
requiring these callbacks. Images/canvas are identified but pixels are not
interpreted. The host must return only authorized data. website_import_data
publishes a quota-accounted UTF-8 export beneath uploads; website_import_resource
and website_pull stream authorized files into the same owned workspace.
website_push sends selected local files or owned remote pipeline artifacts to an
adapter-defined destination. Native record import is distinct from file delivery.

When no explicit AGENT_WEBSITE_SITES is configured, the local server can add
trusted localhost and detected LAN origins for development. An explicit
allowlist always takes precedence. Independent production sites configure per-site
credentials and origins and exchange single-use codes for in-memory iframe bearer
logins. This flow does not rely on third-party cookies.

Website binding metadata is private session state. The website secret and
binding internals are excluded from public model and run metadata.

## HTTP interfaces

interfaces/web.py is a standard-library ThreadingHTTPServer. It serves both the
assistant UI and the JSON/SSE API.

Main read endpoints:

- GET / and GET /assistant serve the assistant UI;
- GET /assistant-demo serves the canonical embedding fixture;
- GET /health and GET /config expose health and non-secret configuration;
- GET /sessions lists sessions; GET /sessions/<id>/messages reads session messages;
- GET /runs, GET /runs/<id>, and GET /runs/<id>/events inspect durable runs;
- GET /knowledge/jobs/<id> inspects knowledge ingestion;
- GET /knowledge/jobs/<id>/events?session_id=<id>&after=N returns resumable
  ingestion events, and /knowledge/jobs/<id>/stream provides SSE;
- GET /workspace and GET /workspace/file inspect session files.

Main write endpoints:

- POST /run and POST /run_stream start durable runs;
- POST /approve and POST /approve_stream resume approved runs;
- POST /workspace/files uploads files;
- PATCH /sessions/<id> updates session metadata;
- DELETE /sessions/<id> removes session-owned state; DELETE /workspace/files/<path>
  removes one workspace file;
- POST /website/demo-token, /website/connect, /website/context,
  /website/poll, /website/respond, and /website/disconnect implement the bridge.

### Frontend source and delivery

`frontend/` is the single source directory for browser code. `src/App.tsx`
composes the main workspace, while `src/features/` contains the assistant and
demo pages, session navigation, composer, workspace panel, message rendering,
artifact viewers, and approval controls. The pages share `src/api.ts`,
`src/types.ts`, the icons in `src/components/icons.tsx`, and an application error
boundary. Workspace artifacts are rendered from public metadata and
workspace-relative paths.

Vite builds `index.html`, `assistant.html`, and `assistant-demo.html` into a
clean `frontend/dist/` directory. Generated JavaScript and CSS have hashed
filenames under `/static/`; public assets include the stable
`/static/assistant-embed.js` integration script and favicon. `interfaces/web.py`
serves this output at the existing page URLs alongside the API. Generated
output is ignored by Git; deploy the entire build, and make source changes in
`frontend/src/` or `frontend/public/`. There is no separate `web_ui/` source or
delivery directory.

Run `npm --prefix frontend ci` and `npm --prefix frontend run build` before
starting the Python web server. During development, Vite serves frontend
assets directly and proxies API calls to a separately running backend. See
the [frontend guide](../frontend/README.md) for commands and backend selection.
Persistent data remains under the repository-root `runtime/` or configured
external paths; rebuilding the frontend does not touch it.
The Python server must be launched with the repository root as its working
directory because the default runtime paths are relative to the current process
directory after the legacy path helper was removed.

## Guardrails and security

harness/guardrails.py contains input and output tripwires for sensitive
biological inputs, empty answers, and biological claims that lack tool results.
Tool guardrails add the common execution envelope.

Important boundaries are:

- model tools cannot access host paths directly;
- public paths are relative to the active workspace;
- symlink and traversal escapes are rejected;
- website origins are exact and authenticated;
- website requests are scoped to a session and binding instance;
- knowledge crawlers reject credentials and private network targets;
- pipeline_shell does not expose arbitrary shell syntax;
- provider credentials stay in infrastructure;
- website secrets never enter public run metadata;
- durable workers do not automatically replay interrupted side effects.

Multi-user tool workers run in unprivileged containers with filesystem, network,
CPU, memory, process, and time limits. Local personal mode retains the existing
executor. Public provider and embedding requests use capability-specific host
brokers; durable knowledge operations use fixed ownership-checked service methods.
Installed shell, Snakemake, and Nextflow plugins run in detached container workers;
WDL plugins use the Cromwell/S3 broker. `pipeline_engine/contracts.py` selects the
adapter from the manifest, separately from `isolation/pipeline_policy.py` execution
exclusions. The selected local plugin folder is mounted read-only; user files still
use private staging. Readiness is reported by `tools/capabilities.py`;
see [supported routes and limits](user_isolation.md#what-is-isolated).

## Configuration

Important environment variables include:

| Variable | Purpose |
| --- | --- |
| OPENROUTER_API_KEY | model provider credential |
| OPENROUTER_API_BASE | OpenRouter-compatible API base URL |
| AGENT_MODEL_KEY | default configured model alias |
| EMBEDDING_MODEL | embedding model identifier; defaults to `nvidia/llama-nemotron-embed-vl-1b-v2:free`, with `openai/text-embedding-3-small` and `qwen/qwen3-embedding-8b` also supported |
| AGENT_SESSION_DB | SDK SQLiteSession database |
| AGENT_METADATA_DIR | application session metadata directory |
| AGENT_SESSIONS_DIR | session workspace root |
| AGENT_RUN_DB | durable agent run database |
| AGENT_RUN_WORKERS | run worker count |
| AGENT_KNOWLEDGE_DB | knowledge database |
| AGENT_KNOWLEDGE_WORKERS | knowledge worker count |
| AGENT_KNOWLEDGE_CRAWLER | auto, http, or scrapy |
| AGENT_WEBSITE_SITES | exact trusted website origins |
| AGENT_WEBSITE_SECRET | website bridge HMAC secret |
| AGENT_WEBSITE_DB | website bridge SQLite database |
| AGENT_WEBSITE_CLIENTS_FILE | private JSON configuration for independent website clients |
| AGENT_WEBSITE_CLIENTS | inline client configuration; overrides the file |
| AGENT_PDB_DIR | root-relative default directory for direct PDB downloads |
| AGENT_ALPHAFOLD_DIR | root-relative default directory for direct AlphaFold downloads |
| AGENT_NCBI_DOWNLOAD_DIR | root-relative default prefix for direct NCBI downloads |

### Choosing an embedding model

Set `EMBEDDING_MODEL` before starting BioAgent. The current default is
`nvidia/llama-nemotron-embed-vl-1b-v2:free`; `openai/text-embedding-3-small`
and `qwen/qwen3-embedding-8b` are also supported:

```bash
export EMBEDDING_MODEL=qwen/qwen3-embedding-8b
python -B -m interfaces.web --host 127.0.0.1 --port 8000
```

You can set it for one launch without exporting it:

```bash
EMBEDDING_MODEL=openai/text-embedding-3-small \
  python -B -m interfaces.web --host 127.0.0.1 --port 8000
```

Restart BioAgent after changing the variable. New knowledge collections and
evidence indexes use the selected model. Existing collections and indexes keep
the model recorded when they were created; create a new collection or rebuild
an index to re-embed existing content.

Model aliases and the default model are defined in models/config.py. The
default model key is gpt-5.6-sol and the default maximum agent turns is 20.
Environment-specific secrets should be supplied outside source control.

## Testing and operational checks

The architecture smoke suite is intentionally boundary oriented:

- evals.smoke_architecture;
- evals.smoke_function_boundary;
- web_bridge.tests.test_protocol;
- evals.smoke_knowledge;
- evals.smoke_session_artifacts;
- evals.smoke_session_history;
- evals.smoke_approvals;
- evals.smoke_pipeline_config;
- evals.smoke_pipeline_runtime;
- evals.smoke_atomic_tools;
- evals.smoke_model_provider;
- evals.smoke_local_transport;
- evals.smoke_reporting.

Run a focused smoke test after changing one boundary and the full suite before
changing the public contract. For HTTP or browser changes, also verify the
health endpoint, a fresh session, a durable run with event polling, and the
trusted website connect/context path.

## Extension rules

When adding a capability:

1. Decide whether it is an atomic FunctionTool, an Agent-as-tool specialist,
   a knowledge job, a pipeline definition, or infrastructure.
2. Keep the public SDK schema small and return a stable result model.
3. Keep provider clients, credentials, host paths, and retry policy below the
   public tool boundary.
4. Add the tool explicitly to its function_tools group and registry path.
5. Add a specialist only when composition needs focused instructions or nested
   reasoning.
6. Make long work durable and expose status and persisted events.
7. Preserve workspace-relative public paths.
8. Add a smoke test at the boundary that changed.
9. Update docs/web_integration.md when the website contract changes.
10. Update this document when a runtime boundary, public endpoint, or persistence
    model changes.

The independent `web_bridge/browser/` and `web_bridge/transfer/` modules separate
actual host-tab observation from backend data exchange. Transfer commands persist
in the bridge database and carry the mapped external subject, selected file
manifest and opaque destination. Website backends advertise their destination
fields, poll commands, renew leases and acknowledge receipts. MSCAN-specific
project/sample creation stays in its adapter; standalone sessions are accessible
only through the command's scoped file/upload grants.
