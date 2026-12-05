from app.ai.evaluation import field_metrics, binary_metrics, evaluate_cases


def test_field_metrics_normalize_whitespace_and_case():
    result = field_metrics({"name": "Ravi Kumar", "district": " Ghaziabad "},
                           {"name": "ravi   kumar", "district": "Ghaziabad"})
    assert result["correct_fields"] == 2
    assert result["accuracy"] == 1.0


def test_field_metrics_empty_ground_truth_is_safe():
    assert field_metrics({}, {})["accuracy"] is None


def test_binary_metrics_counts_and_rates():
    result = binary_metrics([True, True, False, False], [True, False, True, False])
    assert (result["tp"], result["fp"], result["tn"], result["fn"]) == (1, 1, 1, 1)
    assert result["precision"] == 0.5
    assert result["recall"] == 0.5


def test_evaluate_cases_reports_categories_and_counts():
    result = evaluate_cases([
        {"category": "clean", "expected_fields": {"name": "A"}, "predicted_fields": {"name": "A"},
         "expected_missing_field_flag": False, "predicted_missing_field_flag": False},
        {"category": "missing", "expected_fields": {"name": "B"}, "predicted_fields": {"name": "B"},
         "expected_missing_field_flag": True, "predicted_missing_field_flag": True},
    ])
    assert result["dataset_size"] == 2
    assert result["category_counts"] == {"clean": 1, "missing": 1}
    assert result["field_extraction"]["accuracy"] == 1.0
    assert result["missing_field_detection"]["recall"] == 1.0
    assert "not a live" in result["evaluation_note"]


def test_binary_metrics_empty_input():
    assert binary_metrics([], [])["accuracy"] is None
