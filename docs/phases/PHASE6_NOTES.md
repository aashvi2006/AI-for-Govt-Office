# Phase 6 — Officer Evidence & Finding Review UI

Phase 6 adds a frontend review panel to the existing officer application dossier. It retrieves the latest verification run via the officer review queue and the verification-run report endpoint, displays scores and findings/evidence, supports finding dispositions (confirmed, dismissed, needs_follow_up), per-finding remarks and an overall review note, and submits to the Phase 5 officer-review endpoint.

## Files added
- `frontend/src/pages/officer/OfficerEvidenceReview.tsx`

## Files modified
- `frontend/src/pages/officer/ApplicationReview.tsx` — embeds the evidence/finding review panel in the officer application dossier.

## Test
From `frontend/` run:
- `npm install`
- `npm run build`
- `npm run lint`

This UI relies on the API and requires an officer/admin JWT and an application with a verification run. Evidence is rendered as text/JSON from the verification report, not as an unrestricted file-serving endpoint.
