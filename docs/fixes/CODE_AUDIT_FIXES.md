# Code audit and fixes

Applied to JanSahayak-AI-cleaned.zip (Phase 13). Merge this patch at the project root. No files need deletion.

## Changes
- Officer decisions now enforce assignment. Final decisions cannot be reopened via verification, review, or document inspection.
- Completed document intake assigns an active officer with the smallest current open caseload; admins can explicitly assign or reassign through PATCH /api/admin/applications/{aid}/assignment with {"officerId":"..."}. No officer available leaves the application unassigned. No new admin UI for assignment.
- Citizen-only application creation, active-service restriction, collision-resistant references.
- Applicant-only document edits before review or when action is requested; enforce configured file formats and sizes. Delete database record before deleting stored file.
- AI extraction no longer sets a document to AI-verified simply because fields were extracted.
- Explicit frontend mock mode; no fallback after API errors.
- Admin provisioning requires an explicit initial password of at least 12 characters; existing demo passwords are no longer reset at startup. Bcrypt byte-limit guard added.
- Certificate regex forwarded to containers; duplicate creation/verification audit timeline entries skipped.

## Validation
59 tests passed, including six new workflow cases. All Python sources compiled. Existing Phase 8 timeline test module could not be collected because python-jose is unavailable, and pip could not fetch it. npm ci --offline failed because Vite is not cached. Docker, live Gemini and full API integration not verified. No production security certification. Demo accounts still default to enabled in local Docker configuration; disable them and set a strong JWT secret before deployment. Celery verification task remains a placeholder; current synchronous workflow retained.

## Changed files
- `README.md`
- `backend/app/api/routes/admin.py`
- `backend/app/api/routes/applications.py`
- `backend/app/api/routes/documents.py`
- `backend/app/api/routes/officer.py`
- `backend/app/api/routes/verification.py`
- `backend/app/core/security.py`
- `backend/app/core/workflow.py`
- `backend/app/schemas/schemas.py`
- `backend/scripts/create_admin.py`
- `backend/tests/test_workflow_guards.py`
- `docker-compose.yml`
- `frontend/.env.example`
- `frontend/src/pages/admin/Users.tsx`
- `frontend/src/services/adminService.ts`
- `frontend/src/services/api.ts`
