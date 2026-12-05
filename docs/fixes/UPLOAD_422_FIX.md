# Upload 422 Fix (Integrated Phases 1-7)

## Why HTTP 422 occurred
FastAPI's automatic multipart/form validation can return a generic 422 when any expected field (`applicationId`, `requirementId`, `documentType`, `title`, or `file`) is absent or the multipart request is parsed incorrectly. The log line alone does not identify which field was missing.

## Fixes
- The backend upload endpoint now parses multipart form data itself and accepts both camelCase and snake_case names for application, requirement, and document type.
- Missing fields produce a clear HTTP 400 message naming the missing field(s), instead of a generic FastAPI 422 response.
- The frontend Axios client no longer sets a global JSON Content-Type. Multipart uploads let Axios/browser generate the multipart boundary.
- Upload service no longer overrides Content-Type for its FormData request.
- Phases 1-7 remain integrated; upload validation, access checks, hashing, duplicate checking, replacement behavior and secure preview remain in place.

## Tests
- Backend suite: 22 passed (1 existing Pillow deprecation warning).
- Python compileall: passed.
- Frontend production build: blocked by missing `vite/client` and Node type definitions in the local dependency tree; not verified.
- Docker/live upload: not tested in this environment.

## Local rebuild
Run from the project root:

```bash
docker compose down
docker compose up --build
```

In browser DevTools > Network, inspect the upload request. It should use `multipart/form-data` with a generated boundary. If the server returns 400, its response now identifies the missing field(s); if it returns 413/400, inspect the file size or validation message.
