"""Reproducible deterministic classification and retrieval evaluation."""
import json
from pathlib import Path
from ..workflow.classifier import classify_request

def evaluate_dataset(dataset_path: str) -> dict:
    cases = [json.loads(line) for line in Path(dataset_path).read_text(encoding="utf-8").splitlines() if line.strip()]
    correct_cat = correct_priority = correct_review = 0
    rows = []
    for case in cases:
        pred = classify_request(case["question"])
        cat_ok = pred["category"] == case["expected_category"]
        priority_ok = pred["priority"] == case["expected_priority"]
        review_ok = bool(case["expected_human_review"]) == (pred["priority"] == "REQUIRES_HUMAN_APPROVAL" or pred["category"] == "SECURITY")
        correct_cat += cat_ok; correct_priority += priority_ok; correct_review += review_ok
        rows.append({"id": case["id"], "predicted_category": pred["category"], "expected_category": case["expected_category"],
                     "predicted_priority": pred["priority"], "expected_priority": case["expected_priority"],
                     "category_correct": cat_ok, "priority_correct": priority_ok, "review_correct": review_ok})
    n = max(1, len(cases))
    return {"dataset_size": len(cases), "classification_accuracy": round(correct_cat/n, 4),
            "priority_accuracy": round(correct_priority/n, 4), "human_review_decision_accuracy": round(correct_review/n, 4),
            "retrieval_quality": "Not computed by this classification-only command; use retrieval evaluator with judged relevant chunk IDs.",
            "groundedness_faithfulness": "Requires answer-level evidence judgments or a calibrated evaluator; not inferred from classification accuracy.",
            "response_relevance": "Requires human or reference-answer evaluation; not inferred from classification accuracy.",
            "case_results": rows,
            "limitations": ["Rule-based classifier baseline; dataset is small and synthetic.", "Metrics are not a substitute for held-out, representative production evaluation.", "Human-review accuracy checks the declared routing rule, not operational outcomes."]}
