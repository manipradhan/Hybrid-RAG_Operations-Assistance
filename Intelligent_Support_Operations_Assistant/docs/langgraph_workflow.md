# LangGraph workflow

The ingestion and retrieval modules are reused without modification. The workflow layer is implemented with `StateGraph` in `src/support_assistant/workflow/graph.py`.

## Nodes

- `classify`: deterministic baseline classifier produces category, priority, confidence and signals.
- Category handler nodes: `payment_handler`, `fee_handler`, `technical_handler`, `security_handler`, `general_handler`. These are explicit policy extension points; they do not execute financial actions.
- `retrieve`: invokes the existing `QueryService` (query analysis, rewriting, hybrid Chroma/BM25 retrieval, RRF, optional reranking and parent expansion).
- `generate`: invokes the existing answer generator and LLM service.
- `validate`: checks response/citation baseline and routes warnings to human review.
- `human_review`: returns a pending-review response and does not execute the requested action.
- `retrieval_only` and `finalize`: produce the corresponding terminal result.

## Routing

`classify` conditionally selects one of five category handler nodes. After retrieval, approval-sensitive and security requests route to `human_review`; retrieval-only calls route to `retrieval_only`; other requests route to `generate`. Validation failures route to `human_review`.

## State

The shared `SupportState` TypedDict carries request ID, question, classification, priority, confidence, handler, retrieved chunks, context, sources, answer, validation, review decision, status and workflow trace.

## Checkpointing

The compiled graph uses LangGraph's in-memory `MemorySaver` by default. A thread ID is returned for traceability and can be passed to `run(..., thread_id=...)`. In-memory checkpoints are process-local and disappear on restart. For durable multi-worker deployments, replace this with a persistent checkpointer (for example, a supported PostgreSQL checkpointer) and configure authentication/authorization around thread access.

## Safety boundary

The workflow only classifies, retrieves and drafts guidance. It does not retry payments, reverse fees, change accounts, reset passwords or perform security remediation. Those actions require authenticated downstream services and explicit authorization/approval controls.
