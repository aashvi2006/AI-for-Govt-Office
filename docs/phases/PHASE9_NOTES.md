# Phase 9 — Advanced Document Indicators

## Integrated
- Added `backend/app/ai/document_indicators.py`, a conservative rule-based analyzer for preliminary indicators.
- Certificate/serial candidate detection and optional deployment-configured full-match regex via `DOCUMENT_CERTIFICATE_REGEX`.
- Labelled date extraction; issue/expiry ordering, expiry and future-issue indicators where dates can be identified.
- Optional QR decoding for raster images when OpenCV is installed; decoder absence is reported as unavailable, not a failed document.
- PDF signature-form-field presence check using pypdf. This does **not** cryptographically validate signature integrity or signer trust.
- Preliminary metadata inspection for image/PDF files. Metadata is not treated as evidence of manipulation.
- Trusted issuer verification is explicitly not performed without an authorized integration.
- Added officer/admin protected endpoint `GET /api/documents/{document_id}/indicators`, restricted by the application's access rules, and audited.
- Added officer review UI section with per-document indicator results.

## Configuration
- Optional `DOCUMENT_CERTIFICATE_REGEX` environment variable can configure an expected identifier pattern. Invalid patterns are surfaced as unavailable.
- QR decoder uses optional OpenCV availability; without it, the endpoint reports QR extraction unavailable. Do not infer authenticity from a QR payload.

## Tests
- Phase 9 unit tests: 3 passed.
- Regression tests (document validation, OCR quality, extraction, deterministic verification, officer review) with Phase 9: 25 passed.
- Backend compileall: passed.
- Full test collection remains blocked by missing `python-jose` (`jose`), which prevented collection of Phase 8 timeline test.
- Frontend build and Docker/E2E not verified in this environment.

## Safety/decision guardrails
- This feature only surfaces indicators for human review; it does not assert authenticity, fraud, eligibility, or an official decision.
- No trusted-issuer endpoint/network lookup is attempted.
