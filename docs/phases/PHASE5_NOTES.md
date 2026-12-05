# Phase 5 — Human-in-the-loop Officer Review

Phase 5 adds a review workflow on top of Phases 1–4. Automated checks remain advisory; only authorized officers/admins can record finding dispositions or application decisions.

## Added
- `backend/app/ai/officer_review.py`: pure helper functions for finding dispositions and review-queue summaries.
- `GET /api/officer/review-queue`: list non-final applications and latest verification summary (officer/admin only).
- `POST /api/officer/applications/{application_id}/review`: record finding-level review actions (`confirmed`, `dismissed`, `needs_follow_up`) and remarks on the latest report; records an audit log.
- Stable `findingId` values assigned to findings during verification runs.
- `backend/tests/test_phase5_officer_review.py`.

## Review request example

```json
{
  "updates": [
    {
      "findingId": "copy-the-findingId-from-the-verification-report",
      "action": "needs_follow_up",
      "remarks": "Request a clearer supporting document"
    }
  ],
  "reviewNote": "Reviewed the report; follow-up is required."
}
```

Allowed actions: `confirmed`, `dismissed`, `needs_follow_up`. These actions annotate the automated finding; they do not rewrite the machine result or constitute an eligibility determination.

## Endpoint access
- `GET /api/officer/review-queue` — officer/admin
- `POST /api/officer/applications/{aid}/review` — officer/admin; requires an existing verification run
- Existing application decision endpoint remains available.

## Tests
From `backend/`: `PYTHONPATH=. python -m pytest -q tests`

The review queue and review endpoints are API-level workflow additions; a dedicated frontend review UI is not added in this phase.
