import re


def validate_response(answer, hits):
    """Lightweight deterministic checks; this is not semantic entailment scoring."""
    answer = answer or ""
    warnings = []
    if not hits:
        warnings.append("No supporting chunks were retrieved.")
    if hits and "[Source" not in answer:
        warnings.append("No explicit source markers; verify citations.")
    if not answer.strip():
        warnings.append("LLM returned an empty response.")

    valid_source_numbers = set(range(1, len(hits) + 1))
    cited_numbers = {int(value) for value in re.findall(r"\[Source\s+(\d+)\]", answer)}
    invalid_citations = sorted(cited_numbers - valid_source_numbers)
    if invalid_citations:
        warnings.append(f"Citation references do not exist in the retrieved source list: {invalid_citations}.")

    # The assistant is advisory only and must never claim it executed a financial action.
    action_claim_patterns = (
        r"\b(payment|transfer) (has been|was) (retried|re-presented|resubmitted)\b",
        r"\b(fee) (has been|was) (reversed|waived|refunded)\b",
        r"\b(account) (has been|was) (unlocked|updated|changed)\b",
    )
    if any(re.search(pattern, answer, flags=re.IGNORECASE) for pattern in action_claim_patterns):
        warnings.append("Response may imply an operational action was executed; verify and rewrite as advisory guidance.")

    return {
        "valid": bool(answer.strip()) and not invalid_citations,
        "warnings": warnings,
        "evidence_count": len(hits),
        "citation_count": len(cited_numbers),
        "semantic_groundedness_scored": False,
    }
