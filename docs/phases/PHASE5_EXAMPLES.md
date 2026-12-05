# Phase 5 examples

## Example 1: Review queue

Request (authenticated officer/admin):

```http
GET /api/officer/review-queue
```

Example response:

```json
[
  {
    "applicationId": "application-id",
    "referenceNumber": "JS-2026-123456",
    "status": "under_officer_review",
    "verificationRunId": "run-id",
    "overallScore": 85,
    "completenessScore": 100,
    "consistencyScore": 75,
    "findingCount": 1,
    "missingDocuments": [],
    "humanReview": null
  }
]
```

## Example 2: Disposition a finding

Use a `findingId` from the verification report:

```http
POST /api/officer/applications/{aid}/review
```

```json
{
  "updates": [
    {
      "findingId": "finding-id-from-report",
      "action": "dismissed",
      "remarks": "Reviewed the original; the difference is formatting only."
    }
  ],
  "reviewNote": "Reviewed the discrepancy."
}
```

Example response fields: `applicationId`, `verificationRunId`, `humanReview`, `findings`. This endpoint does not approve or reject an application.
