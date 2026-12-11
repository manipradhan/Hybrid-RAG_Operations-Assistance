"""Assessment-scoped document authority defaults and precedence helpers.

The case-study corpus is treated as supplied, trusted reference material. These
values are assessment assumptions, not evidence of formal production approval.
"""

ASSESSMENT_AUTHORITY = {
    "POLICY": "PRIMARY_POLICY",
    "PROCEDURE": "OPERATIONAL_PROCEDURE",
    "FAQ": "REFERENCE",
    "EXCEL_MATRIX": "OPERATIONAL_REFERENCE",
    "REFERENCE_TABLE": "OPERATIONAL_REFERENCE",
    "GENERAL": "REFERENCE",
}

# Explicit precedence stated by the supplied ACH Exception Handling Guide.
DOCUMENT_PRECEDENCE = {
    "ACH_OPERATIONS_MANUAL": 100,
    "ACH_EXCEPTION_HANDLING": 80,
    "PAYMENT_ERROR_CODES": 70,
    "OPERATIONAL_ESCALATION_MATRIX": 70,
    "CUSTOMER_SERVICING_PROCEDURES": 80,
    "SECURITY_INCIDENT_POLICY": 100,
    "FREQUENTLY_ASKED_QUESTIONS": 40,
}


def conservative_authority_defaults(document_type, document_id=None):
    """Return documented defaults for the synthetic assessment corpus.

    Existing explicit metadata must take precedence over these defaults.
    """
    kind = (document_type or "GENERAL").upper()
    return {
        "authority_level": ASSESSMENT_AUTHORITY.get(kind, "REFERENCE"),
        "approval_status": "APPROVED",
        "source_status": "ACTIVE",
        "governance_basis": "ASSESSMENT_CORPUS_ASSUMPTION",
        "authority_rank": DOCUMENT_PRECEDENCE.get((document_id or "").upper(), 50),
    }


def authority_rank(metadata):
    meta = metadata or {}
    if "authority_rank" in meta:
        try:
            return int(meta["authority_rank"])
        except (TypeError, ValueError):
            pass
    return DOCUMENT_PRECEDENCE.get(str(meta.get("document_id", "")).upper(), 50)


def resolve_precedence(hits):
    """Stable-sort hits by authority first, preserving retrieval order on ties."""
    return [item for _, item in sorted(
        enumerate(hits), key=lambda pair: (-authority_rank(pair[1].get("metadata")), pair[0])
    )]
