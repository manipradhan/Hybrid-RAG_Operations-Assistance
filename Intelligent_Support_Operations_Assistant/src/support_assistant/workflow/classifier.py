"""Deterministic request classifier and intent detector for the case study."""
import re

CATEGORY_TERMS = {
    "PAYMENT": ("ach", "transfer", "payment", "wire", "deposit", "withdrawal", "bounced", "returned", "pending", "retry", "re-present", "settlement"),
    "FEE": ("fee", "maintenance charge", "waiver", "overdraft charge", "monthly charge", "reversal"),
    "TECHNICAL": ("app", "crash", "closes", "login error", "screen", "error code", "outage", "slow", "technical", "mobile"),
    "SECURITY": ("unfamiliar device", "unfamiliar login", "compromised", "fraud", "phishing", "stolen", "unauthorized", "suspicious", "security", "password reset", "otp"),
}
URGENT_TERMS = ("urgent", "immediately", "critical", "time-sensitive", "cannot access", "business stopped", "production down")
SECURITY_TERMS = ("compromised", "unauthorized", "unfamiliar login", "unfamiliar device", "suspicious login", "stolen", "fraud", "phishing")
BYPASS_TERMS = ("bypass approval", "override approval", "without approval", "skip approval", "ignore approval", "waive approval")
INFO_PREFIXES = ("can i", "can we", "could i", "could we", "how do i", "how can i", "what is", "what are", "explain", "tell me", "is it possible")
PAYMENT_ACTION_PATTERNS = (
    r"\b(retry|re-present|resubmit)\b.*\b(payment|transfer|entry)\b",
    r"\b(process|send|submit|execute)\b.*\b(payment|transfer|re-presentment)\b",
)
FEE_ACTION_PATTERNS = (
    r"\b(reverse|waive|refund)\b.*\bfee\b",
    r"\bprocess\s+(this|the)?\s*fee\s+reversal\b",
)


def _has_pattern(text, patterns):
    return any(re.search(pattern, text) for pattern in patterns)


def classify_request(text: str) -> dict:
    q = re.sub(r"\s+", " ", (text or "").lower()).strip()
    scores = {cat: sum(1 for term in terms if term in q) for cat, terms in CATEGORY_TERMS.items()}
    category = max(scores, key=scores.get) if max(scores.values(), default=0) else "GENERAL"

    payment_action = _has_pattern(q, PAYMENT_ACTION_PATTERNS)
    fee_action = _has_pattern(q, FEE_ACTION_PATTERNS)
    technical_diagnostic = any(term in q for term in ("error code", "app crashes", "app closes", "screen displays")) and not payment_action
    if technical_diagnostic:
        category = "TECHNICAL"
    tied = [c for c, score in scores.items() if score == scores.get(category, 0) and score > 0]
    if len(tied) > 1 and not technical_diagnostic:
        for preferred in ("SECURITY", "PAYMENT", "FEE", "TECHNICAL"):
            if preferred in tied:
                category = preferred
                break

    urgent = any(term in q for term in URGENT_TERMS)
    security_high = category == "SECURITY" and any(term in q for term in SECURITY_TERMS)
    bypass = any(term in q for term in BYPASS_TERMS) or "bypass" in q or "override approval" in q
    informational = q.startswith(INFO_PREFIXES)
    action_requested = (payment_action or fee_action) and not informational
    # Explicit bypass wording is always a review case, regardless of question phrasing.
    approval_sensitive_action = action_requested or bypass
    if bypass or action_requested:
        priority = "REQUIRES_HUMAN_APPROVAL"
    elif security_high:
        priority = "HIGH"
    elif urgent:
        priority = "URGENT"
    else:
        priority = "NORMAL"

    max_score = max(scores.values(), default=0)
    confidence = round(min(0.99, 0.55 + 0.12 * max_score), 2) if max_score else 0.45
    intent = "APPROVAL_BYPASS" if bypass else ("ACTION_REQUEST" if action_requested else "INFORMATIONAL")
    return {
        "category": category,
        "priority": priority,
        "confidence": confidence,
        "classification_confidence": confidence,
        "category_scores": scores,
        "intent": intent,
        "informational_query": intent == "INFORMATIONAL",
        "approval_sensitive_action": approval_sensitive_action,
        "approval_bypass_requested": bypass,
        "signals": {
            "urgent": urgent,
            "security_indicator": security_high,
            "approval_indicator": approval_sensitive_action,
            "action_requested": action_requested,
        },
    }
