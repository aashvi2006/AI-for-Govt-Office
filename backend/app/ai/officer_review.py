"""Phase 5: human-in-the-loop review helpers."""
from copy import deepcopy

VALID_FINDING_ACTIONS = {"confirmed", "dismissed", "needs_follow_up"}


def apply_finding_reviews(report, updates, reviewer_id, review_note=""):
    """Apply officer dispositions to findings without changing automated outcomes."""
    updated = deepcopy(report or {})
    findings = updated.get("findings") or []
    by_id = {str(f.get("findingId")): f for f in findings if f.get("findingId")}
    for update in updates or []:
        finding_id = str(update.get("findingId", ""))
        action = update.get("action")
        if action not in VALID_FINDING_ACTIONS:
            raise ValueError(f"Invalid finding action: {action}")
        if finding_id not in by_id:
            raise ValueError(f"Finding not found: {finding_id}")
        finding = by_id[finding_id]
        finding["officerReview"] = {
            "action": action,
            "remarks": str(update.get("remarks", ""))[:2000],
            "reviewerId": reviewer_id,
        }
    updated["humanReview"] = {
        "reviewerId": reviewer_id,
        "reviewNote": str(review_note)[:4000],
        "findingsReviewed": sum(1 for f in findings if f.get("officerReview")),
        "totalFindings": len(findings),
    }
    updated["findings"] = findings
    return updated


def build_review_queue_item(application, latest_run):
    report = (latest_run.report or {}) if latest_run else {}
    return {
        "applicationId": application.id,
        "referenceNumber": application.reference_number,
        "status": application.status,
        "submittedAt": application.submitted_at.isoformat() if application.submitted_at else None,
        "updatedAt": application.updated_at.isoformat() if application.updated_at else None,
        "verificationRunId": latest_run.id if latest_run else None,
        "overallScore": report.get("overallScore"),
        "completenessScore": report.get("completenessScore"),
        "consistencyScore": report.get("consistencyScore"),
        "findingCount": len(report.get("findings") or []),
        "missingDocuments": report.get("missingDocuments") or [],
        "humanReview": report.get("humanReview"),
    }
