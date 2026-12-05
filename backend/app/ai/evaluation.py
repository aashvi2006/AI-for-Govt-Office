"""Pure, dependency-light evaluation utilities for Phase 13 synthetic validation."""
from typing import Iterable, Mapping, Any


def normalized(value: Any) -> str:
    if value is None:
        return ""
    return " ".join(str(value).strip().casefold().split())


def field_metrics(expected: Mapping[str, Any], predicted: Mapping[str, Any]) -> dict:
    """Exact normalized match metrics over fields present in the ground truth."""
    keys = list(expected.keys())
    if not keys:
        return {"total_fields": 0, "correct_fields": 0, "accuracy": None, "field_results": []}
    results = []
    correct = 0
    for key in keys:
        exp, pred = normalized(expected.get(key)), normalized(predicted.get(key))
        match = exp == pred
        correct += int(match)
        results.append({"field": key, "match": match})
    return {"total_fields": len(keys), "correct_fields": correct,
            "accuracy": correct / len(keys), "field_results": results}


def binary_metrics(expected: Iterable[bool], predicted: Iterable[bool]) -> dict:
    """Metrics for binary flag evaluation (e.g. missing-field detected)."""
    pairs = list(zip(expected, predicted))
    if not pairs:
        return {"total": 0, "tp": 0, "fp": 0, "tn": 0, "fn": 0,
                "precision": None, "recall": None, "accuracy": None}
    tp = sum(e and p for e, p in pairs)
    fp = sum((not e) and p for e, p in pairs)
    tn = sum((not e) and (not p) for e, p in pairs)
    fn = sum(e and (not p) for e, p in pairs)
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    return {"total": len(pairs), "tp": tp, "fp": fp, "tn": tn, "fn": fn,
            "precision": precision, "recall": recall, "accuracy": (tp + tn) / len(pairs)}


def evaluate_cases(cases: Iterable[dict]) -> dict:
    """Evaluate the supplied case-level ground truth against predictions in each case."""
    cases = list(cases)
    fields_expected, fields_predicted = {}, {}
    expected_flags, predicted_flags = [], []
    categories = {}
    for idx, case in enumerate(cases):
        category = case.get("category", "uncategorized")
        categories[category] = categories.get(category, 0) + 1
        fields_expected.update({f"{idx}:{k}":v for k,v in case.get("expected_fields", {}).items()})
        prefix = f"{idx}:"
        fields_predicted.update({prefix+k:v for k,v in case.get("predicted_fields", {}).items()})
        if "expected_missing_field_flag" in case:
            expected_flags.append(bool(case["expected_missing_field_flag"]))
            predicted_flags.append(bool(case.get("predicted_missing_field_flag", False)))
    return {"dataset_size": len(cases), "category_counts": categories,
            "field_extraction": field_metrics(fields_expected, fields_predicted),
            "missing_field_detection": binary_metrics(expected_flags, predicted_flags),
            "evaluation_note": "Synthetic manifest evaluation only; not a live OCR/Gemini benchmark."}
