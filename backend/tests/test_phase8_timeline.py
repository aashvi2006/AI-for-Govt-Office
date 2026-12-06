from datetime import datetime, timezone
from types import SimpleNamespace

from app.api.routes.applications import _timeline_for_application


class FakeQuery:
    def __init__(self, rows):
        self.rows = rows
    def filter(self, *args, **kwargs):
        return self
    def order_by(self, *args, **kwargs):
        return self
    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, docs, runs, logs, users):
        self.docs, self.runs, self.logs, self.users = docs, runs, logs, users
    def query(self, model):
        name = getattr(model, "__name__", "")
        if name == "Document":
            return FakeQuery(self.docs)
        if name == "VerificationRun":
            return FakeQuery(self.runs)
        if name == "AuditLog":
            return FakeQuery(self.logs)
        if name == "User":
            return FakeQuery(self.users)
        return FakeQuery([])


def test_timeline_includes_document_verification_and_review_events_in_order():
    created = datetime(2026, 1, 1, tzinfo=timezone.utc)
    uploaded = datetime(2026, 1, 2, tzinfo=timezone.utc)
    verified = datetime(2026, 1, 3, tzinfo=timezone.utc)
    app = SimpleNamespace(id="app-1", submitted_at=created)
    doc = SimpleNamespace(
        id="doc-1",
        uploaded_at=uploaded,
        title="Identity document",
        document_type="identity"
    )
    review = {
        "reviewedAt": "2026-01-04T00:00:00+00:00",
        "reviewNote": "Reviewed",
        "reviewedCount": 1
    }
    run = SimpleNamespace(
        id="run-1",
        created_at=verified,
        overall_outcome="review_required",
        report={"humanReview": review, "recommendedAction": "manual_review"}
    )
    db = FakeDB([doc], [run], [], [])

    timeline = _timeline_for_application(db, app)
    stages = [event["stage"] for event in timeline]
    assert "Application Created" in stages
    assert "Document Uploaded" in stages
    assert "AI Verification Completed" in stages
    assert "Officer Findings Reviewed" in stages
    assert timeline == sorted(timeline, key=lambda event: event["timestamp"])


def test_timeline_handles_empty_history():
    app = SimpleNamespace(id="app-2", submitted_at=datetime(2026, 2, 1, tzinfo=timezone.utc))
    timeline = _timeline_for_application(FakeDB([], [], [], []), app)
    assert len(timeline) == 1
    assert timeline[0]["stage"] == "Application Created"
