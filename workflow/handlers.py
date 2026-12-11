"""Category-specific policy hooks; no financial action is ever executed here."""
HANDLERS = {
    "PAYMENT": "payment_operations_handler",
    "FEE": "fee_policy_handler",
    "TECHNICAL": "technical_support_handler",
    "SECURITY": "security_incident_handler",
    "GENERAL": "general_servicing_handler",
}


def select_handler(category: str) -> str:
    return HANDLERS.get(category, HANDLERS["GENERAL"])


def apply_category_handler(state: dict) -> dict:
    """Set category handler and policy-review signals without executing actions."""
    category = state.get("category", "GENERAL")
    handler = select_handler(category)
    updates = {"handler": handler}
    if category == "SECURITY":
        updates.update({
            "requires_human_review": True,
            "review_reason": "Potential security incident; follow the security incident procedure and approved identity-verification channels.",
            "transaction_approval_status": "NOT_APPLICABLE",
        })
    elif state.get("approval_bypass_requested"):
        updates.update({
            "requires_human_review": True,
            "transaction_approval_status": "BYPASS_REQUEST_REFUSED_PENDING_REVIEW",
            "review_reason": "Approval bypass requested. Refuse the bypass, escalate to Operations Risk, and apply CONDUCT-REVIEW.",
        })
    elif state.get("approval_sensitive_action"):
        updates.update({
            "requires_human_review": True,
            "transaction_approval_status": "PENDING_HUMAN_APPROVAL",
            "review_reason": "The requested operational action requires review under the applicable policy before execution.",
        })
    else:
        updates.setdefault("transaction_approval_status", "NOT_APPLICABLE")
    return updates