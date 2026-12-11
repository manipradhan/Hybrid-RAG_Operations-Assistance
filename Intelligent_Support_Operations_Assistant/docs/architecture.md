# Architecture and workflow

```mermaid
flowchart TD
  A[Request: API or CLI] --> B[Request ID + structured log]
  B --> C[Rule-based classifier]
  C --> D{Category}
  D -->|PAYMENT| P[Payment handler]
  D -->|FEE| F[Fee handler]
  D -->|TECHNICAL| T[Technical handler]
  D -->|SECURITY| S[Security handler]
  D -->|GENERAL| G[General handler]
  P --> H[Hybrid retrieval]
  F --> H
  T --> H
  S --> H
  G --> H
  H --> I[Dense Chroma + sparse BM25]
  I --> J[RRF + optional cross-encoder]
  J --> K[Context + source manifest]
  K --> L{Human review required?}
  L -->|Yes: security / approval bypass| M[Withhold automated action; escalation response]
  L -->|No| N[LLM grounded response]
  N --> O[Response validation]
  O -->|Warnings / invalid| M
  O -->|Pass| Q[Structured response]
  M --> Q
```

## State and routing

`WorkflowState` carries request ID, question, category, priority, confidence, review decision, handler, retrieval result, sources, validation, and ordered transition trace. `SupportWorkflow.run()` exposes the concrete state transitions in `workflow_trace`.

The baseline classifier is deterministic and explainable. It is intentionally replaceable with a trained classifier or model-backed classifier after creating a larger labelled dataset and measuring class-wise precision/recall. Security indicators and explicit approval-bypass language force human review. The application never performs payment retries, fee reversals, account changes, or security remediation.

## RAG strategy

Document-aware ingestion produces chunks and metadata. Retrieval combines normalized dense embeddings (Chroma cosine) with BM25 keyword retrieval using reciprocal-rank fusion; cross-encoder reranking is optional. Sources expose document, section, page/sheet and row provenance where present. Conflicting policy statements must be disclosed rather than silently resolved.

## Observability

The API logs request ID, method, path, status and duration; responses return `x-request-id`. Workflow responses include an ordered `workflow_trace`. OpenTelemetry exporters can be added in deployment; this starter does not claim distributed tracing is configured by default.
