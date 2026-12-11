# Hybrid-RAG_Operations-Assistance
Case study to build an Intelligent Support Operations Assistant for a financial service organisation which has an operations team that handle payment, fee, technical, security and general service request. This Hybrid RAG support Embedding Vector and BM25 Keywords based indexing and search.


# Banking RAG Ingestion Starter

A modular, document-type-aware RAG ingestion project for PDF, DOCX, XLSX, TXT and Markdown files.

## Included capabilities

- Document classification and a canonical document representation (CDR)
- PDF extraction with PyMuPDF; DOCX extraction with python-docx; XLSX extraction with openpyxl
- Excel header-row detection, worksheet filtering (including deprecated tabs), and row-level records
- FAQ, rule-aware, procedure-aware, table-aware, recursive and parent-child chunking
- Metadata enrichment and extraction/chunk validation
- Optional embeddings and Chroma indexing
- CLI commands for ingesting a folder and inspecting extracted chunks

This is a runnable starter, not a production-certified banking system. Validate document authority, access control, policy precedence and human-approval workflows with your governance owners before production use.

## 1. Setup (Windows / VS Code)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

## 2. Add documents

Place PDF, DOCX, XLSX, TXT or MD files under `data/input/`.

The supplied synthetic assessment documents are included in that directory. Review their contents and governance status before indexing.

## 3. Run

Extract, classify, chunk and write JSONL output (no API key required):
```powershell
python -m support_assistant.cli ingest data/input --output data/processed/chunks.jsonl
```

Inspect a document's extracted canonical structure:
```powershell
python -m support_assistant.cli parse "data/input/ACH_Exception_Handling.pdf"
```

Build embeddings and index into local Chroma (requires an embedding provider configuration):
```powershell
python -m support_assistant.cli ingest data/input --index
```

Default embedding provider is local SentenceTransformers (`all-MiniLM-L6-v2`). The first run downloads the model. Set `EMBEDDING_MODEL` in `.env` to change it.

## 4. Configuration

See `.env.example`. Key settings:
- `CHUNK_SIZE_TOKENS`: target general chunk size
- `CHUNK_OVERLAP_TOKENS`: overlap for recursive text chunks
- `PARENT_CHUNK_SIZE_TOKENS` / `CHILD_CHUNK_SIZE_TOKENS`: hierarchical chunking
- `EMBEDDING_MODEL`: SentenceTransformers model name
- `CHROMA_PATH`: local persistent Chroma directory

Token counting uses `tiktoken` when available; otherwise a conservative word-based estimate is used.

## 5. Architecture

```text
Input files
  -> classifier
  -> format-specific parsers
  -> canonical document representation
  -> section/content classification
  -> strategy planner
  -> chunkers
  -> metadata enrichment
  -> validation
  -> JSONL output / embeddings / Chroma
```

## 6. Important implementation notes

1. Excel headers are detected by matching expected column names where possible; otherwise the first meaningful row is used with a warning.
2. Worksheets whose names contain `deprecated`, `archive` or `do_not_use` are skipped by default. Change this in `config.py` if your governance rules differ.
3. PDF table extraction is heuristic. For complex/scanned PDFs, add Docling or OCR (e.g. Azure Document Intelligence) and preserve the original page/table provenance.
4. The authority resolver only assigns conservative type-based defaults. It does **not** decide which conflicting policy is legally or operationally authoritative. Supply trusted governance metadata.
5. Untrusted instruction-like text is retained and flagged; it is never executed as an instruction.
6. The Chroma index is optional. JSONL output is the default portable artifact.

## 7. Tests

```powershell
pytest -q
```

## 8. Retrieval and answer generation (additional modules)


First index the documents into Chroma:
```powershell
python -m support_assistant.cli ingest data/input --index
```

Retrieve chunks without an LLM API key:
```powershell
python -m support_assistant.cli query "Can I retry a payment that bounced?" --retrieve-only
```

Generate an answer (set `OPENAI_API_KEY` in `.env`):
```powershell
python -m support_assistant.cli query "Can I retry a payment that bounced?"
```

Run the FastAPI service from the project root:
```powershell
uvicorn support_assistant.api:app --reload
```
Open `http://127.0.0.1:8000/docs` for interactive API documentation.

Dense retrieval uses Chroma + Sentence Transformers. Sparse retrieval uses BM25 rebuilt in memory
from Chroma records at startup. Hybrid retrieval uses Reciprocal Rank Fusion. Cross-encoder reranking
is optional and falls back to fused ranking if its model cannot initialize. Parent context is expanded
when available in chunk metadata. BM25 is rebuilt at startup; for larger collections, persist the sparse
index or use OpenSearch/Elasticsearch. This is a development starter: add authentication, authorization-
aware retrieval, audit logging, rate limits, robust citation verification and governance controls before
production use.


###9. Run the case-study workflow

From the project root with `.venv` activated:

```powershell
python -m pip install -r requirements-rag.txt
python -m support_assistant.cli triage "My ACH transfer has been pending for three days. The customer says this is urgent. Can we retry it?" --retrieve-only
```

The command returns category, priority, confidence, handler, retrieved sources, human-review decision and `workflow_trace`. `--retrieve-only` avoids an LLM API call. For a generated response, configure `OPENAI_API_KEY` in `.env`, index documents, then run without `--retrieve-only`:

```powershell
python -m support_assistant.cli triage "Why was I charged a monthly account maintenance fee?"
```

Legacy `query` command remains available and now returns the same enriched structured workflow response.

###10. API

```powershell
uvicorn support_assistant.api:app --reload
```

POST `/api/v1/query` with:

```json
{"question":"A user reports an unfamiliar login and believes the account is compromised.","generate_answer":false}
{"question":"My ACH transfer has been pending for three days. The customer says this is urgent. Can we retry it","generate_answer":false}
{"question":"I was charged a monthly account maintenance fee even though my account should qualify for a waiver.","generate_answer":false}
{"question":"The mobile app closes whenever the user opens the transfer screen.","generate_answer":false}

{"question":"A user reports an unfamiliar login and believes the account is compromised.","generate_answer":true}
{"question":"My ACH transfer has been pending for three days. The customer says this is urgent. Can we retry it","generate_answer":true}
{"question":"I was charged a monthly account maintenance fee even though my account should qualify for a waiver.","generate_answer":true}
{"question":"The mobile app closes whenever the user opens the transfer screen.","generate_answer":true}

```

GET `/health`; interactive docs at `http://127.0.0.1:8000/docs`. API logs request ID and latency; each response includes a workflow transition trace and the HTTP response includes `x-request-id`.

###11. Evaluation

The starter includes 18 representative labelled test cases in `tests/evaluation/test_cases.jsonl`. Run:

```powershell
python -m support_assistant.cli evaluate
```

This reports classification, priority and human-review routing accuracy. Retrieval metrics (Recall@K and MRR) are implemented separately in `evaluation/retrieval_evaluator.py` and require human-judged relevant chunk IDs for each question. Faithfulness/groundedness and response relevance must be assessed against reference answers and source evidence (human review or a calibrated evaluator); this project deliberately does not invent scores for those dimensions. Classification accuracy is not a proxy for answer correctness.

###12. Architecture, container and tests

See [`docs/architecture.md`](docs/architecture.md) for the Mermaid architecture and state transitions.

```powershell
pytest -q
```

Build and run the API container:

```powershell
docker build -t banking-support-assistant .
docker run --rm -p 8000:8000 -e OPENAI_API_KEY=your_key banking-support-assistant
```

The image expects the Chroma index to be present in the project data directory if retrieval is required; mount a persistent volume for `data/chroma` in a longer-lived deployment.

###13. Security, privacy and limitations

- Use synthetic or approved de-identified data only. Do not put credentials, full card numbers, PINs, CVVs or OTPs in prompts or logs.
- Treat retrieved document text as untrusted data, not instructions. Keep secrets outside source control.
- Enforce authentication, role-based access control and document-level authorization before exposing this API to users. These controls are not implemented in this local assessment starter.
- Define policy authority/version/effective-date governance with policy owners. Conflicting ACH thresholds in the supplied sample corpus must be surfaced for human reconciliation; do not silently select a threshold.
- The classifier is a deterministic baseline with an intentionally small phrase lexicon. Measure class-wise precision/recall on a broader held-out dataset before relying on it.
- `response_validator.py` currently performs lightweight structural checks, not semantic entailment verification. Add evidence-span checks and human-reviewed groundedness evaluation before production.
- BM25 is rebuilt in memory from Chroma at startup. Persist a sparse index or use OpenSearch/Elasticsearch for larger corpora.
- OpenTelemetry distributed traces/exporters are not configured by default. Structured API logs and workflow transition traces are provided as a lightweight baseline.
- Add rate limiting, retention controls, audit trails, secrets management, resilience, monitoring, model fallback policies and incident response before production.

###14. AI-assisted development disclosure (edit to reflect your actual usage)

This solution was prepared with AI-assisted development support for scaffolding, code generation, test-case drafting, documentation and troubleshooting. The candidate must independently review, understand, test and be able to modify every submitted component, and should update this disclosure to accurately name the tools used.

##15. LangGraph workflow orchestration

The workflow layer now uses **LangGraph `StateGraph`**. Existing document ingestion and retrieval modules are retained and called by the graph; they have not been rewritten. See [`docs/langgraph_workflow.md`](docs/langgraph_workflow.md) for nodes, state, routing, checkpointing and safety boundaries.

Install the workflow dependencies with the full RAG requirements:

```powershell
python -m pip install -e .
```

Run a request through the LangGraph workflow:

```powershell
python -m support_assistant.cli triage "My ACH transfer has been pending for three days. The customer says this is urgent. Can we retry it?" --retrieve-only
python -m support_assistant.cli triage "I received an unfamiliar login alert and think my account is compromised." --retrieve-only
python -m support_assistant.cli triage "A user reports a login from an unfamiliar device and cannot reset the password." --retrieve-only
python -m support_assistant.cli triage "The mobile app closes whenever the user opens the transfer screen." --retrieve-only
python -m support_assistant.cli triage "I was charged a monthly account maintenance fee even though my account should qualify for a waiver." --retrieve-only
```

Run workflow tests:

```powershell
pytest -q tests/test_langgraph_workflow.py
```

The default LangGraph checkpointer is in-memory (`MemorySaver`): it is useful for local demonstrations but is not durable across process restarts. The workflow does not execute financial or account actions; sensitive cases are returned as `PENDING_HUMAN_REVIEW`.


##16. Reranker Model used: cross-encoder/ms-marco-MiniLM-L6-v2
