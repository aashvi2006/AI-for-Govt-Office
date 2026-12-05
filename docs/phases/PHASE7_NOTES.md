# Phase 7 — Upload-to-Verification Reliability & Secure Document Access

Phase 7 builds on Phases 1–6 with a focus on making document replacement, secure retrieval, verification reruns, and officer authorization safer.

## Implemented
- Upload reads are bounded to one byte over the configured 10 MB validation cap before validation, limiting memory exposure from oversized uploads.
- Re-uploading for the same requirement replaces the prior document record after the new upload succeeds; prior files are removed after commit. Duplicate-content checks still reject duplicates across different requirements in the same application.
- Added authenticated `GET /api/documents/{document_id}/file` retrieval. It checks application access and resolved storage path containment, uses `nosniff` and private/no-store response headers, and serves only existing stored files.
- Citizen document retrieval remains restricted to the owning application; officers must be assigned; admins are allowed.
- Verification endpoints now enforce application access for citizens/officers/admins.
- Verification reruns refresh extracted-field rows for the application's current documents while retaining historical verification reports.
- Verification runs are audit logged.
- Officer application lists and review queues are restricted to assigned applications for officer role (admins retain broader access).
- Upload UI now requests previews from the authenticated file endpoint and supports image/PDF previews via blob URLs; URLs are cleaned up on component lifecycle changes.

## Testing
- Integrated backend tests: 22 passed, 1 Pillow deprecation warning.
- Python compilation: passed.
- Frontend production build was not verified: `npm ci` timed out in this environment. Run `npm ci` and `npm run build` locally.
- Docker startup and live Gemini/OCR end-to-end were not run in this environment.

## Manual end-to-end test
1. Start Docker Compose.
2. Sign in as a citizen and upload a PDF or supported image to a requirement.
3. Upload a different file to the same requirement and verify the UI shows only the replacement document.
4. Verify the document preview button loads the authenticated preview.
5. Run verification and inspect the report.
6. Run verification a second time and check that extracted field rows do not accumulate duplicates.
7. Sign in as an assigned officer and inspect/review findings.
8. Attempt to access an unassigned application as an officer and confirm access is denied.
