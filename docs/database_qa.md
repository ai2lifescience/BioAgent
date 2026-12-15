# Database question answering

Ask the main agent a database question directly. The same conversation can look up public records, check named sets, analyze a table or save a report. The agent chooses from the tools permitted by the deployment. No additional configuration is required for database questions.

See the [evaluation and limitations](test_reports/dbqa_2026-12-15.md) for the scope of the 80% target.

## Run it

Run from the repository root with the project environment activated and `OPENROUTER_API_KEY` supplied through your secret manager or shell. Docker deployments need worker protocol 4. Rebuild the image and restart the server and workers together. A protocol 3 image lacks the new request fields. See [worker setup](user_isolation.md#build-the-worker-image) for deployment details.

```bash
docker build -f isolation/deploy/Dockerfile -t bioagent-worker:local .
python -B -m interfaces.cli \
  --model-key gpt-5.6-sol --json \
  "Find the chromosome band for human HBB in Ensembl release 110. Name the source."
```

Start the web server as usual. This example uses loopback and multi-user authentication.

```bash
AGENT_AUTH_MODE=multiuser python -B -m interfaces.web --host 127.0.0.1 --port 8000
```

The Python API uses the same agent.

```python
from interfaces.api import handle_request

result = handle_request(
    "Find the chromosome band for human HBB in Ensembl release 110.",
    model_key="gpt-5.6-sol",
)
print(result["answer"], result["evidence"]["outputs"])
```

Continue with the same session ID for follow-up work. Use fresh sessions for independent evaluations.

## Design and ownership

| Location | Responsibility |
| --- | --- |
| [Tool registry](../tools/registry.py) | Register database retrieval alongside analysis and specialist tools under the existing worker policy. |
| [Root agent](../harness/agent.py) | Guide source selection, evidence checks, retry decisions and answer formatting in one set of instructions. |
| [Database FunctionTool](../tools/function_tools/biology/database_lookup.py) | Expose a typed request, validate the result envelope and optionally write workspace evidence. |
| [Registry](../tools/infrastructure/providers/database/registry.py) and [service](../tools/infrastructure/providers/database/service.py) | Declare supported operations, aliases and filters. Validate provider identity, operation, record count and provenance. |
| [Adapters](../tools/infrastructure/providers/database/adapters/) | Translate provider inputs, check source-specific fields and normalize records without importing the agent SDK. |
| [Network policy](../isolation/provider_policy.py) | Restrict provider requests in isolated workers to approved endpoints and methods. |
| [Evaluation](../evals/dbqa_live.py) | Own all benchmark IDs, answer parsing, scoring and comparison. Benchmark data stays outside runtime routing. |

A single deterministic database query belongs in `database_lookup`. Add a provider when another source can satisfy that contract. A separate FunctionTool makes sense when a capability needs different inputs, results or permissions. Consider an Agent-as-tool only if evaluation shows that a recurring task needs multiple dependent decisions and the existing general research specialist cannot handle them reliably.

### Retrieval policy

1. Identify the source, entity, release, organism and requested field. Use `database_lookup` when the operation is supported. Supply candidate symbols together for one membership check.
2. Inspect the record and provenance before changing a provisional answer. For other sources use `pubmed_search` for publications, `web_fetch` for a known page and `web_search` for discovery. Use `evidence_retrieve` to find passages in an existing evidence file.
3. For a short factual question, aim for at most four retrieval rounds. Stop once the evidence resolves the question or searches stop helping. Longer tasks retain access to all permitted tools up to the normal `max_turns` limit. A browser verification challenge suppresses further search requests in that run, including queued parallel calls.
4. Keep the requested output format. If the format permits, identify indirect sources, missing data and unresolved uncertainty. A failed or empty query cannot establish absence.

## Database contract

`database_lookup` accepts `database`, `query`, optional `operation`, `max_results` from 1 to 25 (default 5), optional `taxid`, `release` and `candidates`, plus `export_evidence` (default false). Only supported filters are used. Symbol matching ignores case and filters before limiting the returned records. There is no automatic synonym expansion. Use at most 25 symbols and omit multiple-choice labels.

| Source | Supported scope and limits |
| --- | --- |
| `uniprot`, `quickgo` | UniProt search and QuickGO annotation or gene-product searches support `taxid`. Returned records must confirm a requested taxon. QuickGO ontology term operations take no taxon filter. |
| `interpro`, `kegg`, `pdb`, `alphafold` | Existing source-specific metadata operations. Use a dedicated download tool for files. |
| `ensembl` / `location` | Human chromosome bands from archived MSigDB C1. Use comma-separated symbols, or a band such as `11p15` and optional candidates. Supported Ensembl releases are 110, 112, 114 and 116 (default). Each lookup checks the archive's `exactSource`. The source is a positional gene set, with no base-pair coordinates. The [MSigDB 2023.2.Hs release notes](https://docs.gsea-msigdb.org/MSigDB/Release_Notes/MSigDB_2023.2.Hs/) describe the Ensembl 110 annotation. |
| `msigdb` / `membership` | A live human set by name, archived C6 with `2023.2.Hs`, or a mouse `MP_` phenotype set from `2023.2.Mm` (default) or `2024.1.Mm`. |
| `msigdb` / `gtrd`, `mirdb` | A factor or miRNA identifier selects a human C3 set. These are the [MSigDB GTRD and miRDB subsets](https://www.gsea-msigdb.org/gsea/msigdb/collections.jsp). The miRDB 6.0 attribution uses collection documentation and a checked publication ID. `6.0` selects the upstream version on a live set. `2023.2.Hs` selects an archived collection. Treat results as membership in the specified set only. |
| `clinvar` / `summary` | Public catalogue metadata by numeric ID via [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/). This operation does not interpret a sequence or provide clinical advice. |

### Reading evidence

The outer `status` reports tool execution. For a successful lookup, inspect `data.retrieval_status` and `data.provenance`. The latter includes the operation, endpoint, retrieval time and supplied filters where applicable.

| Retrieval status | Meaning |
| --- | --- |
| `matched` | The provider returned a matching record. Check that it resolves the requested field. |
| `partial` | Results were limited or only some requested locations were resolved. |
| `no_match` | The query returned no matching records. Read warnings for unavailable sets or unmatched symbols. |
| `unsupported_query` | The provider cannot apply the operation or filters. Correct the request or use another source. |
| `version_mismatch` | The available source could not establish the expected release. |

Known missing-record responses can yield `no_match`. Other HTTP failures and malformed provider payloads surface as tool errors. With `export_evidence=true`, a nonempty matched or partial page produces a workspace `EvidenceArtifact` and `data.evidence_path`. Without export the records still reach the model. The run's `evidence.outputs` preserves individual calls and compact retrieval information, while `evidence.tools` lists unique tool names.

`web_fetch` reads bounded HTML, plain text or UTF-8 JSON up to 1.5 MB. It validates JSON before clipping. Its optional `query` selects an excerpt. Web match status measures word coverage in a single body or snippet. It cannot verify a relationship, identify the correct release or replace a typed provider. The isolated HTTP broker retains a 4 MiB ceiling per response, including archive downloads.

## Extend and verify

1. Implement a small adapter returning the [lookup contract](../tools/infrastructure/providers/database/contracts.py). Keep source-specific validation and error handling there. Confirm identifiers and versions before returning positive records.
2. Register the source and its operations and filters. Add only the required endpoints to the isolated worker policy. Exercise accepted and rejected requests with offline fixtures, including malformed HTTP 200 responses.
3. Rebuild workers when tool code changes. Check a public metadata lookup in an isolated session and verify the trace, returned records and optional evidence file.
4. Run offline tests, then review the planned cohort before enabling billable evaluation.

```bash
python -B -m unittest evals.test_annotation_providers evals.test_database_contracts \
  evals.test_web_retrieval_quality evals.test_database_qa evals.test_dbqa_metrics evals.test_dbqa_live
python -B -m evals.dbqa_live --repeats 1
```

The [evaluation report](test_reports/dbqa_2026-12-15.md) records the exact cohort, control, live command, failure accounting and remaining coverage gaps.
