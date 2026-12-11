"""Typed state shared by all LangGraph nodes."""
from typing import Any, TypedDict

class SupportState(TypedDict, total=False):
    request_id: str
    question: str
    generate_answer: bool
    category: str
    priority: str
    intent: str
    informational_query: bool
    approval_sensitive_action: bool
    approval_bypass_requested: bool
    classification_confidence: float
    confidence: float
    category_scores: dict[str, int]
    signals: dict[str, bool]
    handler: str
    requires_human_review: bool
    review_reason: str | None
    transaction_approval_status: str
    retrieval: dict[str, Any]
    retrieved_chunks: list[dict[str, Any]]
    context: str
    answer: str
    sources: list[dict[str, Any]]
    validation: dict[str, Any]
    workflow_trace: list[str]
    status: str
