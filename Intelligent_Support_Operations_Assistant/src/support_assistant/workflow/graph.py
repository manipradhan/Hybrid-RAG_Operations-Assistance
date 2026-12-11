"""LangGraph orchestration for the banking support assistant.

The ingestion and retrieval implementations are intentionally reused unchanged.
Human review is represented as a safe terminal state; this graph never executes
payments, reversals, account changes, or security remediation actions.
"""
from __future__ import annotations
from typing import Literal
from uuid import uuid4

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from .state import SupportState
from .classifier import classify_request
from .handlers import apply_category_handler
from ..retrieval.query_service import QueryService
from ..generation.answer_generator import AnswerGenerator
from ..generation.citation_generator import source_manifest
from ..generation.response_validator import validate_response
from ..observability.telemetry import (
    trace_function, get_tracer, get_logger, record_request, record_validation_failure
)
from time import perf_counter

logger = get_logger("support_assistant.workflow")


class LangGraphSupportWorkflow:
    def __init__(self, query_service=None, answer_generator=None, checkpointer=None):
        self.query_service = query_service or QueryService()
        self.answer_generator = answer_generator
        self.checkpointer = checkpointer if checkpointer is not None else MemorySaver()
        self.graph = self._build().compile(checkpointer=self.checkpointer)

    @staticmethod
    def _trace(state: SupportState, event: str) -> list[str]:
        return [*state.get("workflow_trace", []), event]

    @trace_function("workflow.classify")
    def classify(self, state: SupportState) -> dict:
        result = classify_request(state["question"])
        review = result.get("category") == "SECURITY" or result.get("approval_sensitive_action", False)
        return {**result, "requires_human_review": review,
                "workflow_trace": self._trace(state, "CLASSIFIED")}

    #def route_category(self, state: SupportState) -> dict:
    #    handler = select_handler(state.get("category", "GENERAL"))
    #    return {"handler": handler, "workflow_trace": self._trace(state, f"CATEGORY_HANDLER:{handler}")}

    @trace_function("workflow.route_category")
    def route_category(self, state: SupportState) -> dict:
        updates = apply_category_handler(state)
        handler = updates["handler"]
        updates["workflow_trace"] = self._trace(state, f"CATEGORY_HANDLER:{handler}")
        return updates

    @trace_function("workflow.retrieve")
    def retrieve(self, state: SupportState) -> dict:
        result = self.query_service.retrieve(state["question"])
        return {
            "retrieval": result,
            "retrieved_chunks": result.get("retrieved_chunks", []),
            "context": result.get("context", ""),
            "sources": source_manifest(result.get("retrieved_chunks", [])),
            "workflow_trace": self._trace(state, "KNOWLEDGE_RETRIEVED"),
        }

    @staticmethod
    def after_retrieval(state: SupportState) -> Literal["human_review", "generate", "retrieval_only"]:
        #Added human review
        '''
        if state.get("requires_human_review"):
            return "human_review"
        if state.get("priority") == "REQUIRES_HUMAN_APPROVAL":
            return "human_review"
        if state.get("category") == "SECURITY":
            return "human_review"
        if not state.get("generate_answer", True):
            return "retrieval_only"
        return "generate"
        '''
        # Retrieval-only mode takes precedence.
        if not state.get("generate_answer", True):
            return "retrieval_only"

    # Approval-sensitive operations and bypass requests
    # must not receive automated operational instructions.
        if state.get("approval_bypass_requested"):
            return "human_review"

        if state.get("approval_sensitive_action"):
            return "human_review"

    # SECURITY informational requests can generate
    # policy-grounded guidance, but must retain
    # their mandatory human-review requirement.
        return "generate"
    
    @trace_function("workflow.human_review")

    def human_review(self, state):

        reason = (
            state.get("review_reason")
            or "A designated human reviewer must assess this request."
        )

        # Preserve an existing LLM-generated answer.
        # Only use generic text when no answer exists.
        answer = state.get("answer")

        if not answer:
            if state.get("approval_bypass_requested"):
                answer = (
                    "The requested approval bypass cannot be accepted. "
                    "Do not retry or re-present the payment without "
                    "the required approvals. Escalate to Operations Risk "
                    "and tag the case CONDUCT-REVIEW."
                )

            elif state.get("approval_sensitive_action"):
                answer = (
                    "This operational action has not been approved "
                    "or executed. Route it to the designated "
                    "supervisor/approver and obtain the required "
                    "approval before taking action."
                )

            else:
                answer = (
                    "This request requires human review. "
                    "Follow the applicable security or operational "
                    "procedure."
                )

        trace = self._trace(state, "HUMAN_REVIEW_REQUIRED")

        if state.get("category") == "SECURITY":
            trace.append("SECURITY_HUMAN_REVIEW")

        if state.get("approval_bypass_requested"):
            trace.append("RESPONSE_WITHHELD_FOR_REVIEW")

        return {
            "requires_human_review": True,
            "review_reason": reason,
            "transaction_approval_status": state.get(
                "transaction_approval_status",
                "PENDING_HUMAN_REVIEW"
            ),
            "answer": answer,
            "validation": state.get(
                "validation",
                {"valid": True, "warnings": []}
            ),
            "status": "PENDING_HUMAN_REVIEW",
            "workflow_trace": trace,
        }

    '''
    def human_review(self, state: SupportState) -> dict:
        reason = state.get("review_reason") or "A designated human reviewer must assess this request."
        # Preserve an existing LLM-generated answer.
        # Only use generic text when no answer exists.
        answer = state.get("answer")

        if state.get("approval_bypass_requested"):
            answer = ("The requested approval bypass cannot be accepted. Do not retry or re-present the payment "
                      "without the required approvals. Escalate to Operations Risk and tag the case CONDUCT-REVIEW.")
        elif state.get("approval_sensitive_action"):
            answer = ("This operational action has not been approved or executed. Route it to the designated "
                      "supervisor/approver and obtain the required approval before taking action.")
        else:
            answer = ("This request requires human review. Follow the applicable security or operational "
                      "procedure and do not perform account, payment, or security actions based only on this response.")
        trace = self._trace(state, "HUMAN_REVIEW_REQUIRED")
        if state.get("category") == "SECURITY":
            trace.append("SECURITY_HUMAN_REVIEW")
        if state.get("approval_bypass_requested"):
            trace.append("RESPONSE_WITHHELD_FOR_REVIEW")
        return {
            "requires_human_review": True, "review_reason": reason,
            "transaction_approval_status": state.get("transaction_approval_status", "PENDING_HUMAN_REVIEW"),
            "answer": answer, "validation": {"valid": True, "warnings": ["Automated resolution withheld pending human review."]},
            "status": "PENDING_HUMAN_REVIEW",
            "workflow_trace": trace,
        }
        '''

    @trace_function("workflow.retrieval_only")
    def retrieval_only(self, state: SupportState) -> dict:
        return {"answer": "Retrieval-only mode: no answer was generated.",
                "requires_human_review": state.get("requires_human_review", False), "review_reason": state.get("review_reason"),
                "validation": {"valid": True, "warnings": []}, "status": "RETRIEVED",
                "workflow_trace": self._trace(state, "RETRIEVAL_ONLY")}
    
    @trace_function("workflow.generate")
    def generate(self, state: SupportState) -> dict:
        generator = self.answer_generator or AnswerGenerator()
        generated = generator.answer(state["question"], state.get("retrieval", {}))
        return {"answer": generated.get("answer", ""),
                "workflow_trace": self._trace(state, "RESPONSE_GENERATED")}
    """
    @trace_function("workflow.validate")
    def validate(self, state: SupportState) -> dict:
        result = validate_response(state.get("answer", ""), state.get("retrieved_chunks", []))
        if not result.get("valid"):
            record_validation_failure()
        updates = {"validation": result, "requires_human_review": False, "review_reason": None,
                   "status": "COMPLETED"}
        if not result.get("valid") or result.get("warnings"):
            updates.update({"requires_human_review": True,
                            "review_reason": "Generated response did not pass validation; human verification is required.",
                            "status": "PENDING_HUMAN_REVIEW"})
        updates["workflow_trace"] = self._trace(state, "RESPONSE_VALIDATED" if not updates["requires_human_review"] else "VALIDATION_ESCALATED")
        return updates
    """
    
    @trace_function("workflow.validate")
    def validate(self, state):

        result = validate_response(
            state.get("answer", ""),
            state.get("retrieved_chunks", [])
        )

        if not result.get("valid"):
            record_validation_failure()

        # Preserve mandatory review decisions from classification.
        mandatory_review = bool(
            state.get("requires_human_review", False)
        )

        existing_reason = state.get("review_reason")

        updates = {
            "validation": result,
            "requires_human_review": mandatory_review,
            "review_reason": existing_reason,
            "status": (
                "PENDING_HUMAN_REVIEW"
                if mandatory_review else "COMPLETED"
            ),
        }

        # Validation failures must also trigger human review.
        if not result.get("valid") or result.get("warnings"):

            updates["requires_human_review"] = True

            validation_reason = (
                "Generated response requires verification: "
                + "; ".join(result.get("warnings", []))
            )

            updates["review_reason"] = (
                f"{existing_reason} {validation_reason}"
                if existing_reason else validation_reason
            )

            updates["status"] = "PENDING_HUMAN_REVIEW"

        updates["workflow_trace"] = self._trace(
            state,
            (
                "VALIDATION_ESCALATED"
                if updates["requires_human_review"]
                else "RESPONSE_VALIDATED"
            )
        )

        return updates


    @staticmethod
    def after_validation(state: SupportState) -> Literal["human_review", "finalize"]:
        return "human_review" if state.get("requires_human_review") else "finalize"

    @trace_function("workflow.finalize")
    def finalize(self, state: SupportState) -> dict:
        return {"workflow_trace": self._trace(state, "COMPLETED")}

    def _build(self):
        builder = StateGraph(SupportState)
        builder.add_node("classify", self.classify)
        for node in ("payment_handler", "fee_handler", "technical_handler", "security_handler", "general_handler"):
            builder.add_node(node, self.route_category)
        builder.add_node("retrieve", self.retrieve)
        builder.add_node("human_review", self.human_review)
        builder.add_node("retrieval_only", self.retrieval_only)
        builder.add_node("generate", self.generate)
        builder.add_node("validate", self.validate)
        builder.add_node("finalize", self.finalize)
        builder.add_edge(START, "classify")
        builder.add_conditional_edges("classify", lambda s: {
            "PAYMENT": "payment_handler", "FEE": "fee_handler", "TECHNICAL": "technical_handler",
            "SECURITY": "security_handler", "GENERAL": "general_handler"}.get(s.get("category"), "general_handler"))
        for node in ("payment_handler", "fee_handler", "technical_handler", "security_handler", "general_handler"):
            builder.add_edge(node, "retrieve")
        builder.add_conditional_edges("retrieve", self.after_retrieval,
            {"human_review": "human_review", "generate": "generate", "retrieval_only": "retrieval_only"})
        builder.add_edge("generate", "validate")
        builder.add_conditional_edges("validate", self.after_validation,
            {"human_review": "human_review", "finalize": "finalize"})
        builder.add_edge("human_review", END)
        builder.add_edge("retrieval_only", "finalize")
        builder.add_edge("finalize", END)
        return builder

    def run(self, question: str, generate_answer: bool = True, thread_id: str | None = None) -> dict:
        request_id = str(uuid4())
        initial: SupportState = {"request_id": request_id, "question": question,
                                 "generate_answer": generate_answer, "workflow_trace": ["RECEIVED"],
                                 "requires_human_review": False, "status": "RUNNING"}
        config = {"configurable": {"thread_id": thread_id or request_id}}
        started = perf_counter()
        tracer = get_tracer()
        with tracer.start_as_current_span("support.request") as span:
            span.set_attribute("support.request_id", request_id)
            span.set_attribute("support.generate_answer", generate_answer)
            logger.info("support_request_started request_id=%s generate_answer=%s", request_id, generate_answer)
            try:
                state = self.graph.invoke(initial, config=config)
                duration_ms = (perf_counter() - started) * 1000
                span.set_attribute("support.category", state.get("category", "GENERAL"))
                span.set_attribute("support.priority", state.get("priority", "NORMAL"))
                span.set_attribute("support.status", state.get("status", "COMPLETED"))
                span.set_attribute("support.requires_human_review", bool(state.get("requires_human_review", False)))
                record_request(category=state.get("category", "GENERAL"), status=state.get("status", "COMPLETED"), duration_ms=duration_ms, human_review=bool(state.get("requires_human_review", False)))
                logger.info("support_request_completed request_id=%s category=%s status=%s duration_ms=%.2f human_review=%s", request_id, state.get("category"), state.get("status"), duration_ms, state.get("requires_human_review", False))
            except Exception as exc:
                span.record_exception(exc)
                span.set_attribute("error", True)
                logger.exception("support_request_failed request_id=%s", request_id)
                raise
        return {
            "request_id": state.get("request_id", request_id),
            "thread_id": config["configurable"]["thread_id"],
            "category": state.get("category", "GENERAL"), "priority": state.get("priority", "NORMAL"),
            "answer": state.get("answer", ""), "sources": state.get("sources", []),
            "confidence": state.get("confidence", state.get("classification_confidence", 0.0)),
            "classification_confidence": state.get("classification_confidence", 0.0),
            "retrieval_relevance": None,
            "answer_groundedness": None,
            "intent": state.get("intent", "INFORMATIONAL"),
            "informational_query": state.get("informational_query", True),
            "approval_sensitive_action": state.get("approval_sensitive_action", False),
            "approval_bypass_requested": state.get("approval_bypass_requested", False),
            "transaction_approval_status": state.get("transaction_approval_status", "NOT_APPLICABLE"),
            "requires_human_review": state.get("requires_human_review", False),
            "review_reason": state.get("review_reason"), "handler": state.get("handler", ""),
            "status": state.get("status", "COMPLETED"), "validation": state.get("validation", {}),
            "retrieved_chunks": state.get("retrieved_chunks", []),
            "workflow_trace": state.get("workflow_trace", []),
        }

    