import pytest
from app.ai.officer_review import apply_finding_reviews, build_review_queue_item


def test_review_disposition_and_note_are_persistable():
    report = {"findings": [{"findingId": "f-1", "status": "WARNING", "title": "Name mismatch"}]}
    updated = apply_finding_reviews(
        report,
        [{"findingId": "f-1", "action": "confirmed", "remarks": "Checked original document"}],
        "officer-1",
        "Reviewed original"
    )
    assert updated["findings"][0]["officerReview"]["action"] == "confirmed"
    assert updated["humanReview"]["findingsReviewed"] == 1
    assert report["findings"][0].get("officerReview") is None


def test_invalid_action_rejected():
    with pytest.raises(ValueError):
        apply_finding_reviews(
            {"findings": [{"findingId": "f-1"}]},
            [{"findingId": "f-1", "action": "auto_approve"}],
            "o"
        )


def test_missing_finding_rejected():
    with pytest.raises(ValueError):
        apply_finding_reviews(
            {"findings": []},
            [{"findingId": "missing", "action": "confirmed"}],
            "o"
        )


def test_queue_item_without_run():
    class App:
        id = "a1"
        reference_number = "JS-1"
        status = "under_officer_review"
        submitted_at = None
        updated_at = None
    item = build_review_queue_item(App(), None)
    assert item["applicationId"] == "a1"
    assert item["findingCount"] == 0


def test_queue_item_with_report():
    class App:
        id = "a1"
        reference_number = "JS-1"
        status = "under_officer_review"
        submitted_at = None
        updated_at = None
    class Run:
        id = "r1"
        report = {"overallScore": 80, "findings": [{}, {}], "missingDocuments": ["Income Proof"]}
    item = build_review_queue_item(App(), Run())
    assert item["findingCount"] == 2
    assert item["overallScore"] == 80
    assert item["missingDocuments"] == ["Income Proof"]
